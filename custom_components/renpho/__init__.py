"""Renpho scale integration for Home Assistant."""

from __future__ import annotations

from renpho import RenphoClient

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .const import DOMAIN
from .coordinator import async_setup_coordinator

PLATFORMS = (Platform.SENSOR,)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Renpho from a config entry."""
    domain_data = hass.data.setdefault(DOMAIN, {})
    validated_clients = domain_data.setdefault("_validated_clients", {})
    client = validated_clients.pop(str(entry.unique_id), None)
    if client is None:
        client = RenphoClient(
            entry.data["email"],
            entry.data["password"],
            timeout=(10, 30),
            auto_relogin=False,
        )

    coordinator = await async_setup_coordinator(hass, entry, client)
    domain_data[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a Renpho config entry."""
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    hass.data[DOMAIN].pop(entry.entry_id)
    return True
