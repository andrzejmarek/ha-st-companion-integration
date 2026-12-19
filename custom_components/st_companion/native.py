"""HA-native controls. Send a single authenticated request, never retry a write."""
import asyncio
import hashlib
import hmac
import json
import logging
from .protocol import PROTOCOL, load_key, HOST
import secrets
import time

from aiohttp import ClientError, ClientTimeout
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.core import callback

from . import DOMAIN
from .names import device_name

ERRORS={"denied","busy","blocked","budget","stale","confirm","invalid","unavailable","authorization","429"}


def problem(key, **placeholders):
    return HomeAssistantError(translation_domain=DOMAIN, translation_key=key,
                              translation_placeholders=placeholders)


def control_key(control, spec):
    key = control.rsplit(".", 1)[-1]
    key = {"selectedZone": "selected_zone", "speedBooster": "speed_booster"}.get(key, key)
    if key == "start" and spec.get("arm"):
        key = "start_heat"
    if key == "power" and spec.get("label") == "Zasilanie czujnika":
        key = "sensor_power"
    return ("second_" if spec["part"] == "cavity-01" else "") + key


async def rpc(hass,**fields):
    try:
        if fields.get("track") is True:
            # Capture ordering before yielding for key I/O. Both containers share a host.
            fields["issued_ns"] = time.monotonic_ns()
        host=hass.data.get(DOMAIN,"")
        if not HOST.fullmatch(host):raise ValueError
        key=await hass.async_add_executor_job(load_key,hass.config.config_dir)
        nonce=secrets.token_hex(16)
        body=json.dumps(dict(fields,protocol=PROTOCOL,time=int(time.time()),nonce=nonce),allow_nan=False).encode()
        digest=hmac.digest(key,body,hashlib.sha256).hex()
        async with async_get_clientsession(hass).post(
            f"http://{host}:8101/rpc",data=body,headers={"X-Companion":digest},
            allow_redirects=False,timeout=ClientTimeout(total=85,connect=4)
        ) as resp:
            if resp.status!=200:raise ValueError
            result=await resp.read()
            if not hmac.compare_digest(resp.headers.get("X-Companion",""),hmac.digest(key,result,"sha256").hex()):
                raise ValueError
            payload=json.loads(result)
            if payload.get("protocol")!=PROTOCOL or payload["nonce"]!=nonce:raise ValueError
            return payload["result"]
    except (TimeoutError,OSError,ClientError,ValueError,TypeError,KeyError) as err:
        raise problem("unknown") from err

async def watch_snapshots(hass, coordinator):
    """Wait for signed change notifications. Never call SmartThings from here."""
    logger = logging.getLogger(__name__)
    retry = 1
    while True:
        try:
            version = coordinator.data.get("version")
            if not version:
                await asyncio.sleep(10)
                continue
            current = await rpc(hass, action="watch", version=version)
            if not isinstance(current, str) or len(current) != 24:
                raise ValueError("Invalid snapshot version")
            if current != version and current != coordinator.data.get("version"):
                await coordinator.async_refresh()
                if not coordinator.last_update_success or coordinator.data.get("version") == version:
                    raise ValueError("No newer snapshot")
            retry = 1
        except (HomeAssistantError, ValueError, OSError, TimeoutError) as err:
            logger.debug("Local snapshot notifications unavailable (%s)", type(err).__name__)
            await asyncio.sleep(retry)
            retry = min(30, 2 * retry)

def register(entry,add_entities,domain,cls):
    coord=entry.runtime_data
    known=set()
    @callback
    def discover():
        new=[]
        for device,item in coord.data["devices"].items():
            for control,spec in item.get("controls",{}).items():
                uid=(device,control)
                if spec.get("domain")==domain and uid not in known:
                    known.add(uid)
                    new.append(cls(coord,device,control,spec,entry))
        if new:add_entities(new)
    entry.async_on_unload(coord.async_add_listener(discover))
    discover()

class Native(CoordinatorEntity):
    _attr_has_entity_name=True
    _armed_until=0.0
    def __init__(self,coord,device,control,spec,entry):
        super().__init__(coord)
        self.device,self.control,self.entry=device,control,entry
        self._attr_unique_id=f"{device}_control_{control}"
        self._attr_translation_key=control_key(control,spec)
        self._attr_device_info=DeviceInfo(identifiers={(DOMAIN,device)},
            name=device_name(coord.data["devices"][device]["name"],coord.hass.config.language))

    @property
    def row(self):
        return self.coordinator.data["devices"].get(self.device,{})

    @property
    def spec(self):
        return self.row.get("controls",{}).get(self.control,{})

    @property
    def value(self):
        return self.spec.get("value")

    @property
    def available(self):
        return (super().available and bool(self.spec) and not self.row.get("offline")
                and time.time()<self.row.get("next",0)+120 and
                self.coordinator.data.get("status") not in ("authorization","budget","login","429"))

    @property
    def extra_state_attributes(self):
        return {"blocked_reason":self.spec.get("reason","blocked")} if self.spec.get("blocked") else {}

    async def send(self,value=None,*,track=False):
        if not self.available:raise problem("stale")
        if self.spec.get("blocked"):raise problem(self.spec.get("reason","blocked"))
        arm=self.spec.get("arm",False)
        if arm:
            if time.time()-self.row.get("seen",0)>60:
                raise problem("check_oven")
            signature=(self.row["seen"],self.control)
            if time.monotonic()>self._armed_until or getattr(self,"_signature",None)!=signature:
                self._signature=signature
                self._armed_until=time.monotonic()+15
                raise problem("confirm_heat")
            self._armed_until=0
        result=await rpc(self.hass,action="control",device=self.device,control=self.control,value=value,confirmed=arm,track=track)
        if track and result == "superseded":
            return None
        if track and isinstance(result,dict) and result.get("status")=="sent":
            return result.get("ticket")
        if result!="sent":raise problem(result if isinstance(result,str) and result in ERRORS else "unknown")
        return None
