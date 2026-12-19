"""Request a batched read without sending any appliance command."""
import os
import re
from pathlib import Path
from homeassistant.components.button import ButtonEntity
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .account import account_ready
from . import DOMAIN
from .native import Native,register,problem

def request(key):
    if key!="all" and not re.fullmatch(r"[a-fA-F0-9-]{36}",key):
        raise ValueError
    path=Path("/share")/("st_companion_refresh_"+key)
    try:
        fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    except FileExistsError:
        return
    os.close(fd)

async def async_setup_entry(hass,entry,async_add_entities):
    register(entry,async_add_entities,"button",Action)
    coord=entry.runtime_data
    known=set()
    def discover():
        new=[]
        for key in ["all",*coord.data["devices"]]:
            if key not in known:
                known.add(key)
                new.append(Refresh(coord,key))
        if new:
            async_add_entities(new)
    entry.async_on_unload(coord.async_add_listener(discover))
    discover()

class Refresh(CoordinatorEntity,ButtonEntity):
    _attr_has_entity_name=True
    _attr_icon="mdi:refresh"
    def __init__(self,coord,key):
        super().__init__(coord)
        self.key=key
        self._attr_unique_id="refresh_"+key
        self._attr_translation_key="refresh_all" if key=="all" else "refresh"
        self._attr_device_info=DeviceInfo(identifiers={(DOMAIN,"bridge" if key=="all" else key)})

    @property
    def available(self):
        rows=self.coordinator.data["devices"]
        return super().available and account_ready(self.coordinator.data) and bool(rows) and (self.key=="all" or self.key in rows)

    async def async_press(self):
        data=self.coordinator.data
        if data["status"] in ("login","authorization","budget","reading"):
            raise problem("refresh_blocked",status=data["status"])
        try:
            await self.hass.async_add_executor_job(request,self.key)
        except (ValueError,OSError) as exc:
            raise problem("refresh_failed") from exc

class Action(Native,ButtonEntity):
    @property
    def icon(self):
        return {"start":"mdi:play","pause":"mdi:pause","stop":"mdi:stop","next":"mdi:skip-next"}.get(self.control.split(".")[-1])

    async def async_press(self):
        await self.send()
