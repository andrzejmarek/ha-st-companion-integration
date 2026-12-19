"""Stable option identifiers. Translate labels without changing wire values."""
from homeassistant.components.select import SelectEntity
from .native import Native, register, problem

OPTIONS = {
    "Termoobieg": "convection",
    "Góra i dół": "conventional",
    "Duży grill": "large_grill",
    "Mały grill": "small_grill",
    "Podtrzymywanie ciepła": "keep_warm",
    "Grzanie dolne": "bottom",
    "Termoobieg Eco": "eco_convection",
    "Gotowanie na parze": "steam_cook",
    "Rozmrażanie": "defrost",
    "Termoobieg z parą": "steam_convection",
    "Grill z wentylatorem": "fan_grill",
    "Góra i termoobieg": "top_heat_pluse_convection",
    "Dół i termoobieg": "bottom_convection",
    "Wyrastanie ciasta": "prove_dough",
    "Pizza": "pizza_cook",
    "Suszenie": "drying",
    "Frytkownica powietrzna": "air_fryer",
    "Automatyczny": "auto",
    "Eco": "eco",
    "Intensywny": "intensive",
    "Delikatny": "delicate",
    "Ekspresowy": "express",
    "Płukanie wstępne": "pre_wash",
    "Samoczyszczenie": "self_clean",
    "Cichy": "extra_silence",
    "Dolny kosz": "lower",
    "Górny kosz": "upper",
    "Całość": "all"
}


async def async_setup_entry(hass, entry, async_add_entities):
    register(entry, async_add_entities, "select", Choice)


class Choice(Native, SelectEntity):
    @property
    def _mapping(self):
        values = self.spec.get("options", [])
        mapping = {OPTIONS.get(v, v): v for v in values}
        return mapping if len(mapping) == len(values) else {v: v for v in values}

    @property
    def options(self):
        return list(self._mapping)

    @property
    def current_option(self):
        return next((k for k, v in self._mapping.items() if v == self.value), None)

    async def async_select_option(self, option):
        mapping = self._mapping
        if option not in mapping:
            raise problem("invalid")
        await self.send(mapping[option])
