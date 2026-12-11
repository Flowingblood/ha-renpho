"""Configuration flow for Renpho."""

from __future__ import annotations

from functools import partial
from typing import Any

import requests
import voluptuous as vol
from renpho import RenphoAPIError, RenphoAuthError, RenphoClient

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD
from homeassistant.core import callback

from .const import DOMAIN


class RenphoConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle Renpho account setup and reauthentication."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Set up the account from the Home Assistant UI."""
        errors: dict[str, str] = {}
        if user_input is not None:
            client = RenphoClient(
                user_input[CONF_EMAIL],
                user_input[CONF_PASSWORD],
                timeout=(10, 30),
                auto_relogin=False,
            )
            errors = await self._validate_client(client)
            if not errors:
                await self.async_set_unique_id(str(client.user_id))
                self._abort_if_unique_id_configured()
                self._cache_client(client)
                title = (
                    client.user_info.get("accountName")
                    if client.user_info
                    else None
                ) or user_input[CONF_EMAIL]
                return self.async_create_entry(
                    title=title,
                    data={
                        CONF_EMAIL: user_input[CONF_EMAIL],
                        CONF_PASSWORD: user_input[CONF_PASSWORD],
                    },
                )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_EMAIL): str,
                    vol.Required(CONF_PASSWORD): str,
                }
            ),
            errors=errors,
        )

    async def async_step_reauth(
        self, entry_data: dict[str, Any]
    ) -> ConfigFlowResult:
        """Start reauthentication after a revoked Renpho session."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Confirm the Renpho password for the existing account."""
        entry = self.hass.config_entries.async_get_entry(self.context["entry_id"])
        if entry is None:
            return self.async_abort(reason="reauth_successful")

        errors: dict[str, str] = {}
        if user_input is not None:
            client = RenphoClient(
                entry.data[CONF_EMAIL],
                user_input[CONF_PASSWORD],
                timeout=(10, 30),
                auto_relogin=False,
            )
            errors = await self._validate_client(
                client, expected_user_id=str(entry.unique_id)
            )
            if not errors:
                self._cache_client(client)
                self.hass.config_entries.async_update_entry(
                    entry,
                    data={
                        **entry.data,
                        CONF_PASSWORD: user_input[CONF_PASSWORD],
                    },
                )
                await self.hass.config_entries.async_reload(entry.entry_id)
                return self.async_abort(reason="reauth_successful")

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema(
                {vol.Required(CONF_PASSWORD): str}
            ),
            errors=errors,
            description_placeholders={"email": entry.data[CONF_EMAIL]},
        )

    async def _validate_client(
        self, client: RenphoClient, expected_user_id: str | None = None
    ) -> dict[str, str]:
        """Authenticate without blocking Home Assistant's event loop."""
        try:
            await self.hass.async_add_executor_job(
                partial(client.login, expected_user_id=expected_user_id)
            )
        except RenphoAuthError:
            return {"base": "invalid_auth"}
        except (RenphoAPIError, requests.exceptions.RequestException):
            return {"base": "cannot_connect"}
        return {}

    @callback
    def _cache_client(self, client: RenphoClient) -> None:
        """Reuse the just-validated session during initial entry setup."""
        clients = self.hass.data.setdefault(DOMAIN, {}).setdefault(
            "_validated_clients", {}
        )
        clients[str(client.user_id)] = client
