"""Simulated CLI and HA callbacks only. No hardware or network calls."""
import asyncio
import importlib.util
import sys
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch, AsyncMock
from threading import Thread

def load_light():
    class Native:
        available = True
        value = False
        extra_state_attributes = {}
        def _handle_coordinator_update(self):
            self.async_write_ha_state()
        def async_write_ha_state(self):
            self.states.append(self.is_on)
        async def async_will_remove_from_hass(self):
            pass
    stubs = {
        "homeassistant.components.light": SimpleNamespace(LightEntity=object,ColorMode=SimpleNamespace(ONOFF=1)),
        "homeassistant.core": SimpleNamespace(callback=lambda x:x),
        "dummy.native": SimpleNamespace(Native=Native,register=None)
    }
    file = Path(__file__).resolve().parents[1]/"custom_components/st_companion/light.py"
    spec = importlib.util.spec_from_file_location("dummy.light", file)
    module = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, stubs):
        spec.loader.exec_module(module)
    return module.Lamp


class Optimism(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.lamp = load_light()()
        self.lamp.row = {}
        self.lamp.states = []
        self.lamp.hass = SimpleNamespace(loop=asyncio.get_running_loop())
        self.lamp.send = AsyncMock(return_value="t1")
        self.addAsyncCleanup(self.lamp.async_will_remove_from_hass)

    def receipt(self, ticket, result, value):
        self.lamp.value = value
        self.lamp.row["lamp_receipt"] = dict(ticket=ticket,result=result)
        self.lamp._handle_coordinator_update()

    async def test_old_receipt_and_eventual_mismatch(self):
        await self.lamp.async_turn_on()
        self.receipt("old","matched",False)
        self.receipt("t1","rechecking",False)
        self.assertTrue(all(self.lamp.states))
        self.receipt("t1","different",False)
        self.assertFalse(self.lamp.is_on)
        self.assertFalse(self.lamp.extra_state_attributes["oczekuje_na_potwierdzenie"])

    async def test_error_rolls_back(self):
        self.lamp.send.side_effect = RuntimeError
        with self.assertRaises(RuntimeError):
            await self.lamp.async_turn_on()
        self.assertEqual(self.lamp.states,[True,False])

    async def test_newest_click_wins_out_of_order(self):
        gate = asyncio.Event()
        async def send(value, track):
            if value:await gate.wait()
            return "on" if value else "off"
        self.lamp.send = send
        first = asyncio.create_task(self.lamp.async_turn_on())
        await asyncio.sleep(0)
        self.assertEqual(self.lamp.states, [True])
        await self.lamp.async_turn_off()
        self.receipt("on","matched",True)
        gate.set()
        await first
        self.assertFalse(self.lamp.is_on)
        self.receipt("off","matched",False)
        self.assertIsNone(self.lamp._desired)

    async def test_no_confirmation(self):
        await self.lamp.async_turn_on()
        self.lamp._expire(self.lamp._generation)
        self.assertFalse(self.lamp.is_on)
        self.assertIsNone(self.lamp._timer)
