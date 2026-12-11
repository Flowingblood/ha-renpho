"""Tests for Renpho account authentication in the config flow."""

from unittest.mock import MagicMock, patch

from homeassistant.data_entry_flow import FlowResultType
import requests
from renpho import RenphoAuthError

from custom_components.renpho.const import DOMAIN


async def test_user_flow_creates_entry_after_successful_login(
    hass, enable_custom_integrations
) -> None:
    client = MagicMock()
    client.user_id = 123456
    client.user_info = {"accountName": "Renpho user"}
    client.get_family_members.return_value = []
    client.get_data_counts.return_value = {"scale": [], "compositionScale": []}
    client.get_all_measurements.return_value = []

    with patch(
        "custom_components.renpho.config_flow.RenphoClient",
        return_value=client,
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN,
            context={"source": "user"},
            data={"email": "person@example.com", "password": "test-password"},
        )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Renpho user"
    assert result["data"] == {
        "email": "person@example.com",
        "password": "test-password",
    }
    client.login.assert_called_once()


async def test_user_flow_reports_rejected_credentials(
    hass, enable_custom_integrations
) -> None:
    client = MagicMock()
    client.login.side_effect = RenphoAuthError("Login", 104, "rejected")

    with patch(
        "custom_components.renpho.config_flow.RenphoClient",
        return_value=client,
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN,
            context={"source": "user"},
            data={"email": "person@example.com", "password": "wrong"},
        )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_auth"}


async def test_user_flow_reports_connection_errors(
    hass, enable_custom_integrations
) -> None:
    client = MagicMock()
    client.login.side_effect = requests.exceptions.ConnectionError(
        "network unavailable"
    )

    with patch(
        "custom_components.renpho.config_flow.RenphoClient",
        return_value=client,
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN,
            context={"source": "user"},
            data={"email": "person@example.com", "password": "secret"},
        )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}
