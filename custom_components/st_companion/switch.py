from homeassistant.components.switch import SwitchEntity
from .native import Native,register

async def async_setup_entry(hass,entry,async_add_entities):
    register(entry,async_add_entities,"switch",Toggle)

class Toggle(Native,SwitchEntity):
    @property
    def is_on(self):return self.value
    async def async_turn_on(self,**kwargs):await self.send(True)
    async def async_turn_off(self,**kwargs):await self.send(False)
