import hashlib,json,logging,os,tempfile
from homeassistant.helpers import entity_registry as er
import time
from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.const import EntityCategory
from homeassistant.util.dt import utc_from_timestamp,parse_datetime
from .account import account_ready
from . import DOMAIN
from .names import device_name, reading_key
from .binary_sensor import BINARY

LABELS={"volume":"Głośność","mute":"Wyciszenie","source":"Źródło","illuminance":"Natężenie oświetlenia","sound":"Poziom ciśnienia akustycznego","playback":"Odtwarzanie","mode":"Stan pracy","phase":"Etap programu","end":"Przewidywane zakończenie",
        "target":"Temperatura zadana","temperature":"Temperatura w komorze","power":"Zasilanie",
        "remote":"Zezwolenie na zdalne sterowanie","calls":"Wywołania dodatku dzisiaj (UTC)",
        "quota":"Błędy limitu SmartThings (łącznie)","status":"Stan dodatku","last_ok":"Ostatnia udana operacja"}

LABELS.update(last_command="Wynik ostatniego polecenia",budget="Dzienny limit wywołań dodatku",progress="Postęp według urządzenia",remaining="Szacowany czas do końca",program="Wybrany program",
    brightness="Jasność względna",microwave="Ustawiona moc mikrofal",watts="Pobór mocy",
    channel="Kanał",water_temp="Temperatura wody",rpm="Prędkość wirowania",rinses="Liczba płukań",
    dry_level="Poziom suszenia",humidity="Wilgotność względna")
MEASUREMENTS={
    "temperature":("temperature","°C"),"target":("temperature","°C"),
    "illuminance":("illuminance","lx"),"remaining":("duration","min"),
    "progress":(None,"%"),"volume":(None,"%"),"watts":("power","W"),
    "microwave":("power","W"),"humidity":("humidity","%"),
    "sound":("sound_pressure","dB")}
ICONS={"power":"power","mute":"volume-off","source":"video-input-hdmi","phase":"progress-clock",
    "program":"playlist-check","volume":"volume-high","remote":"remote","mode":"state-machine",
    "progress":"progress-check","brightness":"brightness-6","remaining":"timer-outline"}

async def async_setup_entry(hass,entry,async_add_entities):
    coordinator=entry.runtime_data
    known=set()
    registry=er.async_get(hass)
    previous={}
    active=set()
    def discover():
        new=[]
        def add(device,part,key):
            uid=(device,part,key)
            if uid not in known:
                known.add(uid)
                new.append(Reading(coordinator,*uid))
        for key in ("status","calls","quota","last_ok","budget","last_command"):
            add("bridge","",key)
        for device,item in coordinator.data["devices"].items():
            for part,values in item["parts"].items():
                for key,val in values.items():
                    if key in LABELS and (val is not None or key in ("mode","phase","end","temperature","target","remaining")):
                        add(device,part,key)
        wanted={(dev,label) for dev,item in coordinator.data["devices"].items() for label in item.get("raw",{})}
        mapping={}
        for dev,label in wanted|active:
            uid=raw_uid(dev,label)
            eid=registry.async_get_entity_id("sensor",DOMAIN,uid)
            reg=registry.async_get(eid) if eid else None
            if (dev,label) not in wanted:
                if reg and not reg.disabled_by:
                    registry.async_update_entity(eid,disabled_by=er.RegistryEntryDisabler.INTEGRATION)
                active.discard((dev,label))
                continue
            if reg and reg.disabled_by==er.RegistryEntryDisabler.INTEGRATION:
                reg=registry.async_update_entity(eid,disabled_by=None)
            if reg:
                mapping.setdefault(dev,{})[label]=eid+(" · wyłączona w HA" if reg.disabled_by else "")
            if (dev,label) not in active:
                active.add((dev,label))
                new.append(Attribute(coordinator,dev,label))
        for dev,part,key in known:
            eid=registry.async_get_entity_id("sensor",DOMAIN,f"{dev}_{part}_{key}")
            if eid: mapping.setdefault(dev,{})["#"+part+"."+key]=eid
        for dev,item in coordinator.data["devices"].items():
            for part,values in item["parts"].items():
                for key in values.keys() & BINARY.keys():
                    eid=registry.async_get_entity_id("binary_sensor",DOMAIN,f"{dev}_{part}_{key}")
                    if eid: mapping.setdefault(dev,{})["#"+part+"."+key]=eid
            for control,spec in item.get("controls",{}).items():
                eid=registry.async_get_entity_id(spec["domain"],DOMAIN,f"{dev}_control_{control}")
                if eid:
                    reg=registry.async_get(eid)
                    mapping.setdefault(dev,{})["@"+control]=eid+(" · wyłączona w HA" if reg and reg.disabled_by else "")
            eid=registry.async_get_entity_id("button",DOMAIN,"refresh_"+dev)
            if eid:
                mapping.setdefault(dev,{})["#refresh"]=eid
                info=registry.async_get(eid)
                if info and info.device_id:mapping[dev]["@device"]=info.device_id
        if mapping!=previous:
            previous.clear()
            previous.update(mapping)
            hass.async_add_executor_job(publish,mapping)
        if new:
            async_add_entities(new)
    entry.async_on_unload(coordinator.async_add_listener(discover))
    discover()

class Reading(CoordinatorEntity,SensorEntity):
    _attr_has_entity_name=True
    def __init__(self,coord,device,part,key):
        super().__init__(coord)
        self.device,self.part,self.key=device,part,key
        self._attr_unique_id=f"{device}_{part}_{key}"
        profile=coord.data["devices"].get(device,{}).get("profile")
        self._attr_translation_key=reading_key(profile,part,key)
        if device=="bridge":
            self._attr_entity_category=EntityCategory.DIAGNOSTIC
            name="ST Companion"
        else:
            name=device_name(coord.data["devices"][device]["name"],coord.hass.config.language)
        self._attr_device_info=DeviceInfo(identifiers={(DOMAIN,device)},name=name)
        if key in MEASUREMENTS:
            self._attr_device_class,self._attr_native_unit_of_measurement=MEASUREMENTS[key]
            if key in ("temperature","illuminance","watts","humidity","sound"):
                self._attr_state_class="measurement"
        if key in ICONS: self._attr_icon="mdi:"+ICONS[key]
        if key in ("end","last_ok"):
            self._attr_device_class="timestamp"

    @property
    def available(self):
        if not super().available or self.device=="bridge":
            return super().available
        item=self.coordinator.data["devices"].get(self.device,{})
        return account_ready(self.coordinator.data) and self.part in item.get("parts",{}) and time.time()<item.get("next",0)+120

    @property
    def native_value(self):
        data=self.coordinator.data
        if self.device=="bridge":
            val=data.get(self.key)
            if self.key=="last_command":
                return (val or {}).get("result","idle")
            return utc_from_timestamp(val) if self.key=="last_ok" and val else val
        val=data["devices"].get(self.device,{}).get("parts",{}).get(self.part,{}).get(self.key)
        if self.key=="end" and val:
            stamp=parse_datetime(str(val))
            return stamp if stamp and stamp.tzinfo else None
        if self.key in MEASUREMENTS and val is not None:
            try: return float(val)
            except (TypeError,ValueError): return None
        if isinstance(val,bool):
            return "on" if val else "off"
        return val

    @property
    def extra_state_attributes(self):
        if self.device=="bridge" and self.key=="last_command":
            return self.coordinator.data.get("last_command",{})
        if self.key in {"program", "phase", "mode", "dry_level", "water_temp", "rpm", "playback"}:
            raw = self.native_value
            if raw is not None:
                return {"raw_value": raw}
        return None

class Attribute(CoordinatorEntity,SensorEntity):
    _attr_has_entity_name=True
    _attr_icon="mdi:tag-outline"

    def __init__(self,coord,device,label):
        super().__init__(coord)
        self.device,self.label=device,label
        self._attr_unique_id=raw_uid(device,label)
        from .names import attribute_name
        self._attr_name=attribute_name(label,coord.hass.config.language)
        self._attr_device_info=DeviceInfo(identifiers={(DOMAIN,device)},
            name=device_name(coord.data["devices"][device]["name"],coord.hass.config.language))

    @property
    def row(self):
        return self.coordinator.data["devices"].get(self.device,{}).get("raw",{}).get(self.label)

    @property
    def available(self):
        item=self.coordinator.data["devices"].get(self.device,{})
        return super().available and account_ready(self.coordinator.data) and not item.get("offline") and time.time()<item.get("next",0)+120 and bool(self.row)

    @property
    def native_value(self):
        value=(self.row or [None])[0]
        if value in ("",None): return None
        return value if len(value)<=255 else value[:254]+"…"

    @property
    def extra_state_attributes(self):
        value,unit,stamp=self.row or [None]*3
        attrs={"smartthings_attribute":self.label,"reported_at":stamp,"reported_unit":unit}
        if value and len(value)>255: attrs["full_value"]=value
        return attrs

def raw_uid(device,label):
    return device+"_raw_"+hashlib.sha256(label.encode()).hexdigest()

def publish(mapping):
    path="/share/st_companion_entities.json"
    try:
        with tempfile.NamedTemporaryFile(dir="/share",mode="w",delete=False) as f:
            json.dump(mapping,f)
        os.replace(f.name,path)
    except OSError:
        logging.getLogger(__name__).warning("Cannot write entity map")
