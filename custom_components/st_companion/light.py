"""Optimistic HA lamp with per-write acknowledgements from the add-on."""
import asyncio
from homeassistant.components.light import LightEntity, ColorMode
from homeassistant.core import callback
from .native import Native, register


async def async_setup_entry(hass, entry, async_add_entities):
    register(entry, async_add_entities, "light", Lamp)


class Lamp(Native, LightEntity):
    _attr_color_mode = ColorMode.ONOFF
    _attr_supported_color_modes = {ColorMode.ONOFF}
    _desired = None
    _ticket = None
    _timer = None
    _generation = 0

    @property
    def is_on(self):
        return self.value if self._desired is None else self._desired

    @property
    def extra_state_attributes(self):
        return {**super().extra_state_attributes, "oczekuje_na_potwierdzenie": self._desired is not None}

    @callback
    def _clear(self):
        if self._timer:
            self._timer.cancel()
        self._timer = self._desired = self._ticket = None

    @callback
    def _expire(self, generation):
        if generation == self._generation:
            self._clear()
            self.async_write_ha_state()

    @callback
    def _handle_coordinator_update(self):
        receipt = self.row.get("lamp_receipt", {})
        if self._desired is not None and (not self.available or (
                self._ticket and self._ticket == receipt.get("ticket")
                and receipt.get("result") not in ("sent", "rechecking"))):
            self._clear()
        super()._handle_coordinator_update()

    async def async_will_remove_from_hass(self):
        self._generation += 1
        self._clear()
        await super().async_will_remove_from_hass()

    async def _set(self, value):
        self._generation += 1
        generation = self._generation
        self._clear()
        self._desired = value
        self._timer = self.hass.loop.call_later(15, self._expire, generation)
        self.async_write_ha_state()
        try:
            ticket = await self.send(value, track=True)
        except (Exception, asyncio.CancelledError):
            self._expire(generation)
            raise
        if generation == self._generation and self._desired is not None:
            self._ticket = ticket
            if ticket is None:  # backwards-compatible add-on
                self._clear()
            self._handle_coordinator_update()

    async def async_turn_on(self, **kwargs):
        await self._set(True)

    async def async_turn_off(self, **kwargs):
        await self._set(False)
