"""Pure data mapping helpers for Renpho measurements."""

from __future__ import annotations

from collections import defaultdict
from datetime import UTC, datetime
import math
import re
from typing import Any

from .const import METRICS, Metric


def numeric_value(value: Any) -> float | None:
    """Return a finite numeric value without treating booleans as measurements."""
    if isinstance(value, bool) or value is None:
        return None
    try:
        converted = float(value)
    except (OverflowError, TypeError, ValueError):
        return None
    return converted if math.isfinite(converted) else None


def measurement_timestamp(measurement: dict[str, Any]) -> int | None:
    """Return the measurement epoch timestamp in seconds."""
    timestamp = numeric_value(measurement.get("timeStamp"))
    if timestamp is None or timestamp <= 0:
        return None
    try:
        result = int(timestamp)
        datetime.fromtimestamp(result, UTC)
    except (OSError, OverflowError, ValueError):
        return None
    return result


def measurement_identity(profile_id: str, measurement: dict[str, Any]) -> tuple:
    """Build a stable in-memory identity for a measurement row."""
    return (
        profile_id,
        str(measurement.get("id", "")),
        measurement_timestamp(measurement),
        tuple(str(measurement.get(metric.api_key)) for metric in METRICS),
    )


def build_profiles(
    primary_id: str,
    primary_name: str,
    family_members: list[dict[str, Any]],
    measurements: list[dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    """Group API rows by person and identify each person's newest measurement."""
    profiles: dict[str, dict[str, Any]] = {
        str(primary_id): {"name": primary_name, "measurements": []}
    }

    for member in family_members:
        member_id = member.get("id")
        if member_id is None:
            continue
        profile_id = str(member_id)
        name = member.get("accountName")
        profiles.setdefault(
            profile_id,
            {"name": name if isinstance(name, str) and name else "Renpho profile", "measurements": []},
        )

    for measurement in measurements:
        raw_profile_id = measurement.get("bUserId")
        profile_id = str(primary_id if raw_profile_id is None else raw_profile_id)
        profiles.setdefault(
            profile_id,
            {"name": f"Renpho profile {profile_id}", "measurements": []},
        )
        profiles[profile_id]["measurements"].append(measurement)

    for profile in profiles.values():
        profile_measurements = profile["measurements"]
        newest = max(
            profile_measurements,
            key=lambda row: measurement_timestamp(row) or 0,
            default=None,
        )
        profile["last_measurement"] = (
            datetime.fromtimestamp(measurement_timestamp(newest), UTC)
            if newest is not None and measurement_timestamp(newest) is not None
            else None
        )
        profile["values"] = (
            {
                metric.key: numeric_value(newest.get(metric.api_key))
                for metric in METRICS
            }
            if newest is not None
            else {}
        )

    return profiles


def statistic_id(profile_id: str, metric_key: str) -> str:
    """Return a stable external-statistics ID for one profile and metric."""
    safe_profile_id = re.sub(r"[^a-z0-9_]+", "_", profile_id.lower()).strip("_")
    return f"renpho:{safe_profile_id or 'profile'}_{metric_key}"


def hourly_statistics(
    measurements: list[dict[str, Any]],
    metric: Metric,
    selected_hours: set[datetime] | None = None,
) -> list[dict[str, Any]]:
    """Aggregate weigh-ins into Home Assistant's hourly external statistics."""
    values_by_hour: dict[datetime, list[float]] = defaultdict(list)

    for measurement in measurements:
        timestamp = measurement_timestamp(measurement)
        value = numeric_value(measurement.get(metric.api_key))
        if timestamp is None or value is None:
            continue
        start = datetime.fromtimestamp(timestamp, UTC).replace(
            minute=0, second=0, microsecond=0
        )
        if selected_hours is None or start in selected_hours:
            values_by_hour[start].append(value)

    return [
        {
            "start": start,
            "mean": sum(values) / len(values),
            "min": min(values),
            "max": max(values),
        }
        for start, values in sorted(values_by_hour.items())
    ]
