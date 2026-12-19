from homeassistant.components.number import NumberEntity,NumberMode,NumberDeviceClass
from .native import Native,register

async def async_setup_entry(hass,entry,async_add_entities):
    register(entry,async_add_entities,"number",Setting)

class Setting(Native,NumberEntity):
    _attr_mode=NumberMode.BOX
    def __init__(self,coord,device,control,spec,entry):
        super().__init__(coord,device,control,spec,entry)
        self._attr_native_unit_of_measurement=spec["unit"]
        if spec["unit"]=="°C":self._attr_device_class=NumberDeviceClass.TEMPERATURE

    @property
    def native_min_value(self):return self.spec.get("minimum",0)
    @property
    def native_max_value(self):return self.spec.get("maximum",100)
    @property
    def native_step(self):return self.spec.get("step",1)
    @property
    def native_value(self):return self.value
    async def async_set_native_value(self,value):await self.send(value)
