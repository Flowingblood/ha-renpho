"""Coordinator for Renpho cloud data and historic statistics."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from importlib import import_module
import json
import logging
from typing import Any

import requests
from renpho import (
    RenphoAPIError,
    RenphoAuthError,
    RenphoClient,
    RenphoSessionError,
)

from homeassistant.components.recorder.models import (
    StatisticData,
)
from homeassistant.components.recorder.statistics import async_add_external_statistics
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DEFAULT_SCAN_INTERVAL_HOURS, DOMAIN, METRICS
from .data import (
    build_profiles,
    hourly_statistics,
    measurement_identity,
    statistic_id,
)

_LOGGER = logging.getLogger(__name__)
_STATISTIC_MEAN_TYPE = getattr(
    import_module("homeassistant.components.recorder.models.statistics"),
    "StatisticMeanType",
    None,
)


class RenphoDataCoordinator(DataUpdateCoordinator[dict[str, dict[str, Any]]]):
    """Fetch Renpho scale measurements and import their history into Recorder."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        client: RenphoClient,
        email: str,
    ) -> None:
        """Initialize the coordinator."""
        self.client = client
        self.email = email
        self._seen_measurements: set[tuple] = set()
        self._family_members: list[dict[str, Any]] | None = None
        self._counts_fingerprint: str | None = None
        self._measurements: list[dict[str, Any]] | None = None
        self._recorder_warning_logged = False
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(hours=DEFAULT_SCAN_INTERVAL_HOURS),
        )

    async def _async_update_data(self) -> dict[str, dict[str, Any]]:
        """Fetch all current profile readings, preserving API errors."""
        try:
            primary_id, primary_name, family_members, measurements = (
                await self.hass.async_add_executor_job(self._fetch)
            )
        except RenphoSessionError as err:
            raise ConfigEntryAuthFailed(
                "The Renpho session expired or was replaced. Sign in again."
            ) from err
        except RenphoAuthError as err:
            raise ConfigEntryAuthFailed(
                "Renpho rejected the saved credentials. Sign in again."
            ) from err
        except (RenphoAPIError, requests.exceptions.RequestException) as err:
            raise UpdateFailed(
                "Renpho could not return scale measurements. Check the connection "
                "and try again."
            ) from err

        profiles = build_profiles(
            primary_id, primary_name, family_members, measurements
        )
        self._import_new_history(profiles)
        return profiles

    def _fetch(
        self,
    ) -> tuple[str, str, list[dict[str, Any]], list[dict[str, Any]]]:
        """Run the synchronous Renpho client away from Home Assistant's loop."""
        if self.client.user_id is None:
            self.client.login()
        primary_id = str(self.client.user_id)
        user_info = self.client.user_info or {}
        primary_name = user_info.get("accountName") or self.email
        if self._family_members is None:
            self._family_members = self.client.get_family_members()

        device_info = self.client.get_data_counts(
            names=["scale", "compositionScale"]
        )
        counts_fingerprint = _counts_fingerprint(device_info)
        if (
            self._measurements is None
            or counts_fingerprint != self._counts_fingerprint
        ):
            family_ids = [
                member["id"]
                for member in self._family_members
                if isinstance(member, dict) and member.get("id") is not None
            ]
            self._measurements = self.client.get_all_measurements(
                extra_user_ids=family_ids, device_info=device_info
            )
            self._counts_fingerprint = counts_fingerprint

        return (
            primary_id,
            primary_name,
            self._family_members,
            self._measurements,
        )

    def _import_new_history(self, profiles: dict[str, dict[str, Any]]) -> None:
        """Upsert only new or changed hourly buckets as external statistics."""
        if "recorder" not in self.hass.config.components:
            if not self._recorder_warning_logged:
                _LOGGER.warning(
                    "Recorder is not enabled; Renpho historic graphs will not be imported"
                )
                self._recorder_warning_logged = True
            return

        for profile_id, profile in profiles.items():
            measurements = profile["measurements"]
            new_identities = {
                measurement_identity(profile_id, measurement)
                for measurement in measurements
            } - self._seen_measurements
            if not new_identities:
                continue

            changed_hours = {
                timestamp_hour
                for identity in new_identities
                if (timestamp := identity[2]) is not None
                and (timestamp_hour := _hour_start(timestamp)) is not None
            }
            if changed_hours:
                for metric in METRICS:
                    statistics = hourly_statistics(
                        measurements, metric, changed_hours
                    )
                    if not statistics:
                        continue
                    metadata = {
                        "has_sum": False,
                        "name": f"{profile['name']} {metric.name}",
                        "source": DOMAIN,
                        "statistic_id": statistic_id(profile_id, metric.key),
                        "unit_of_measurement": metric.unit,
                    }
                    if _STATISTIC_MEAN_TYPE is None:
                        metadata["has_mean"] = True
                    else:
                        metadata["mean_type"] = _STATISTIC_MEAN_TYPE.ARITHMETIC
                        metadata["unit_class"] = metric.unit_class
                    async_add_external_statistics(
                        self.hass,
                        metadata,
                        [StatisticData(**statistic) for statistic in statistics],
                    )

            self._seen_measurements.update(new_identities)


def _hour_start(timestamp: int) -> datetime | None:
    """Return a UTC hour boundary for a valid epoch timestamp."""
    if timestamp <= 0:
        return None
    return datetime.fromtimestamp(timestamp, UTC).replace(
        minute=0, second=0, microsecond=0
    )


def _counts_fingerprint(device_info: dict[str, Any]) -> str:
    """Normalize per-table counts to detect new weigh-ins cheaply."""
    tables = []
    for store in ("scale", "compositionScale"):
        entries = []
        for item in device_info.get(store) or []:
            if not isinstance(item, dict):
                continue
            user_ids = item.get("userIds") or []
            if not isinstance(user_ids, (list, tuple, set)):
                user_ids = [user_ids]
            entries.append(
                (
                    str(item.get("tableName", "")),
                    str(item.get("count", "")),
                    tuple(sorted(str(user_id) for user_id in user_ids)),
                )
            )
        tables.append((store, tuple(sorted(entries))))
    return json.dumps(tables, separators=(",", ":"))


async def async_setup_coordinator(
    hass: HomeAssistant, entry: ConfigEntry, client: RenphoClient
) -> RenphoDataCoordinator:
    """Create and perform the first refresh for a config entry."""
    coordinator = RenphoDataCoordinator(
        hass, entry, client, entry.data["email"]
    )
    await coordinator.async_config_entry_first_refresh()
    return coordinator
