"""Consume only the local, filtered snapshot from the CLI app."""
import json
import logging
import time
from datetime import timedelta
from pathlib import Path
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .protocol import validated_host, load_key

DOMAIN = "st_companion"

def read_snapshot(config_dir, pairing_key=None):
    try:
        path=Path("/share/st_companion.json")
        if path.is_symlink() or path.stat().st_size>16777216:
            raise ValueError
        data=json.loads(path.read_text())
        if not isinstance(data, dict):
            raise ValueError
        validated_host(data, pairing_key if pairing_key is not None else load_key(config_dir))
        if not isinstance(data["devices"],dict) or not -60<time.time()-data["time"]<180:
            raise ValueError
        for key,item in data["devices"].items():
            if not isinstance(item,dict) or not isinstance(item.get("parts"),dict) or not isinstance(item.get("name"),str):
                raise ValueError
            if not isinstance(item.get("next"),(int,float)) or not all(isinstance(v,dict) for v in item["parts"].values()):
                raise ValueError
            if not isinstance(item.get("raw",{}),dict): raise ValueError
            for row in item.get("raw",{}).values():
                if row is not None and (not isinstance(row,list) or len(row)!=3 or not isinstance(row[0],str)): raise ValueError
        return data
    except (OSError,ValueError,TypeError,KeyError) as err:
        raise UpdateFailed("No current, authenticated snapshot from ST Companion") from err

class CompanionCoordinator(DataUpdateCoordinator):
    """Keep the live listener scoped to this entry."""

    snapshot_watch = None


async def async_setup_entry(hass,entry):
    async def refresh():
        data=await hass.async_add_executor_job(read_snapshot, hass.config.config_dir)
        hass.data[DOMAIN]=data["hostname"]
        return data
    coordinator=CompanionCoordinator(hass,logging.getLogger(__name__),name=DOMAIN,
        update_method=refresh,update_interval=timedelta(seconds=10),config_entry=entry)
    await coordinator.async_config_entry_first_refresh()
    from .native import rpc
    from .watch import SnapshotWatch
    from homeassistant.exceptions import HomeAssistantError
    try:
        if await rpc(hass,action="ping")=="pong":
            logging.getLogger(__name__).info("Companion RPC authenticated")
    except HomeAssistantError:
        logging.getLogger(__name__).warning("Companion RPC unavailable, check app and key pairing")
    from .registry import reconcile
    await reconcile(hass, entry, coordinator.data["devices"])
    entry.runtime_data=coordinator
    await hass.config_entries.async_forward_entry_setups(entry,["sensor","binary_sensor","button","switch","light","select","number","media_player"])
    watcher = coordinator.snapshot_watch = SnapshotWatch(hass, coordinator, rpc)
    watcher.task = entry.async_create_background_task(hass, watcher.run(), "Companion live snapshots")
    return True

async def async_unload_entry(hass,entry):
    unloaded=await hass.config_entries.async_unload_platforms(entry,["sensor","binary_sensor","button","switch","light","select","number","media_player"])
    if unloaded:
        await entry.runtime_data.snapshot_watch.stop()
        hass.data.pop(DOMAIN,None)
    return unloaded
