"""Binary measurements reported by the selected appliances."""
import time
from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .account import account_ready
from . import DOMAIN
from .names import device_name

BINARY={
    "door":("Drzwi","door","mdi:door"),
    "detected":("Wykryto dźwięk","sound","mdi:waveform"),
    "listening":("Funkcja wykrywania dźwięku",None,"mdi:microphone"),
    "child_lock":("Blokada rodzicielska",None,"mdi:lock"),
    "auto_open":("Automatyczne otwieranie po cyklu",None,"mdi:door-open"),
    "lamp":("Stan oświetlenia","light","mdi:lightbulb"),
}

async def async_setup_entry(hass,entry,async_add_entities):
    coord=entry.runtime_data
    known=set()
    def discover():
        new=[]
        for device,item in coord.data["devices"].items():
            for part,values in item["parts"].items():
                for key in values.keys() & BINARY.keys():
                    uid=(device,part,key)
                    if uid not in known:
                        known.add(uid)
                        new.append(BinaryReading(coord,*uid))
        if new: async_add_entities(new)
    entry.async_on_unload(coord.async_add_listener(discover))
    discover()

class BinaryReading(CoordinatorEntity,BinarySensorEntity):
    _attr_has_entity_name=True
    def __init__(self,coord,device,part,key):
        super().__init__(coord)
        self.device,self.part,self.key=device,part,key
        self._attr_unique_id=f"{device}_{part}_{key}"
        label,self._attr_device_class,self._attr_icon=BINARY[key]
        self._attr_translation_key=("second_" if part=="cavity-01" else "")+key
        self._attr_device_info=DeviceInfo(identifiers={(DOMAIN,device)},
            name=device_name(coord.data["devices"][device]["name"],coord.hass.config.language))

    @property
    def is_on(self):
        return self.coordinator.data["devices"].get(self.device,{}).get("parts",{}).get(self.part,{}).get(self.key)

    @property
    def available(self):
        item=self.coordinator.data["devices"].get(self.device,{})
        return super().available and account_ready(self.coordinator.data) and self.is_on is not None and time.time()<item.get("next",0)+120
