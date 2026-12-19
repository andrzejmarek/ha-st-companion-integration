"""Companion 0.5.3. Everything here runs offline."""
import importlib.util
import json
from pathlib import Path
import struct
import sys
import tempfile
import time
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch, Mock

ROOT = Path(__file__).resolve().parents[1]
COMP = ROOT / "custom_components" / "st_companion"


KEY="1"*36
def module(name):
    spec = importlib.util.spec_from_file_location("mock_st."+name, COMP/(name+".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Registry(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.names = module("names")
        self.dr, self.er = Mock(), Mock()
        self.er.RegistryEntryDisabler.INTEGRATION = "integration"
        with patch.dict(sys.modules, {"mock_st":NS(DOMAIN="st_companion"),"mock_st.names":self.names,
                "homeassistant.helpers":NS(device_registry=self.dr,entity_registry=self.er)}):
            self.reg = module("registry")
    def test_names(self):
        self.assertEqual(self.names.device_name("Light Sensor - TV A"), "Czujnik światła TV A")
        self.assertEqual(self.names.device_name("Piekarnik"), "Piekarnik")
        self.assertEqual(self.names.attribute_name("main.switch.switch"), "Switch")

    async def test_names_respect_ownership(self):
        hass=NS(config=NS(language="en"))
        def device(owner):
            return NS(id=owner,identifiers={("st_companion",KEY)},config_entry_id=owner,name="Old")
        self.dr.async_entries_for_config_entry.return_value = [device("entry"),device("other")]
        await self.reg.reconcile(hass,NS(entry_id="entry"),{KEY:dict(name="Oven")})
        self.dr.async_get.return_value.async_update_device.assert_called_once_with("entry",name="Oven")
        self.er.async_get.assert_not_called()

    def test_brand(self):
        for file in [*COMP.glob("brand/*.png"), *ROOT.glob("st_companion/*.png")]:
            data = file.read_bytes()
            self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
            w,h=struct.unpack(">II",data[16:24])
            if "icon" in file.name:
                self.assertEqual(w,h)
                self.assertEqual(w, (512 if "@" in file.name else 256) if file.parent.name=="brand" else 128)
            else:
                self.assertGreater(w,h)
