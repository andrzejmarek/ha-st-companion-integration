"""Refresh device names without changing user overrides or registry identifiers."""
from homeassistant.helpers import device_registry as dr

from . import DOMAIN
from .names import device_name


async def reconcile(hass, entry, devices):
    registry = dr.async_get(hass)
    for device in list(dr.async_entries_for_config_entry(registry, entry.entry_id)):
        if getattr(device, "is_composite_device", False):
            continue
        if hasattr(device, "config_entry_id"):
            owned = device.config_entry_id == entry.entry_id
        else:  # Older HA releases support shared devices.
            owned = device.config_entries == {entry.entry_id}
        if not owned or len(device.identifiers) != 1:
            continue
        domain, key = next(iter(device.identifiers))
        if domain != DOMAIN:
            continue
        if key in devices:
            name = device_name(devices[key]["name"],getattr(hass.config,"language","pl"))
            if device.name != name:
                registry.async_update_device(device.id, name=name)
