"""Tests for surfaced Renpho session failures."""

from unittest.mock import MagicMock

import pytest
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import UpdateFailed
from pytest_homeassistant_custom_component.common import MockConfigEntry
from renpho import RenphoAPIError, RenphoSessionError

from custom_components.renpho.const import DOMAIN
from custom_components.renpho.coordinator import RenphoDataCoordinator


async def test_revoked_session_requests_reauthentication(hass) -> None:
    client = MagicMock()
    client.user_id = None
    client.login.side_effect = RenphoSessionError("Measurements", 403, "expired")
    entry = MockConfigEntry(domain=DOMAIN, data={"email": "person@example.com"})
    coordinator = RenphoDataCoordinator(hass, entry, client, "person@example.com")

    with pytest.raises(ConfigEntryAuthFailed):
        await coordinator._async_update_data()


async def test_api_failure_is_reported_as_update_failed(hass) -> None:
    client = MagicMock()
    client.user_id = None
    client.login.side_effect = RenphoAPIError("Login", 429, "rate limited")
    entry = MockConfigEntry(domain=DOMAIN, data={"email": "person@example.com"})
    coordinator = RenphoDataCoordinator(hass, entry, client, "person@example.com")

    with pytest.raises(UpdateFailed):
        await coordinator._async_update_data()


async def test_history_is_only_refetched_when_counts_change(hass) -> None:
    client = MagicMock()
    client.user_id = 123
    client.user_info = {"accountName": "Renpho user"}
    client.get_family_members.return_value = []
    client.get_all_measurements.return_value = []
    client.get_data_counts.side_effect = [
        {"scale": [{"tableName": "measurements_info_3", "count": 1, "userIds": [123]}]},
        {"scale": [{"tableName": "measurements_info_3", "count": 1, "userIds": [123]}]},
        {"scale": [{"tableName": "measurements_info_3", "count": 2, "userIds": [123]}]},
    ]
    entry = MockConfigEntry(domain=DOMAIN, data={"email": "person@example.com"})
    coordinator = RenphoDataCoordinator(hass, entry, client, "person@example.com")

    coordinator._fetch()
    coordinator._fetch()
    coordinator._fetch()

    assert client.get_all_measurements.call_count == 2
