"""Simulate entry reloads with a pending local request."""
import asyncio
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch, AsyncMock

from test_053 import module


class WatchTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        with patch.dict(sys.modules, {"homeassistant.exceptions": SimpleNamespace(
                HomeAssistantError=RuntimeError)}):
            self.watch = module("watch")
        self.watch.STOP_TIMEOUT = 0.1
        self.version = "a"*24
        self.coord = SimpleNamespace(data=dict(version=self.version, watch_cancel=True),
                                     async_refresh=AsyncMock(), last_update_success=True)
        self.calls = []
        self.ready = asyncio.Event()
        self.finish = asyncio.Event()

    async def start(self, hang=False):
        async def rpc(hass, **fields):
            self.calls.append(fields)
            if fields["action"] == "watch":
                self.ready.set()
                await self.finish.wait()
                return self.version
            if hang:
                await self.finish.wait()
            self.finish.set()
            return "released"
        self.listener = self.watch.SnapshotWatch(None, self.coord, rpc)
        self.listener.task = asyncio.create_task(self.listener.run())
        await asyncio.wait_for(self.ready.wait(), 1)
        await asyncio.wait_for(self.listener.stop(), 1)
        self.assertTrue(self.listener.task.done())
        self.assertIsNone(self.listener.pending)
        self.coord.async_refresh.assert_not_called()

    async def test_unload_drains_the_exact_request(self):
        await self.start()
        self.assertFalse(self.listener.task.cancelled())
        self.assertRegex(self.calls[0]["watch_id"], r"^[a-f0-9]{32}$")
        self.assertEqual(self.calls[1:], [dict(action="unwatch", watch_id=self.calls[0]["watch_id"])])
        await self.listener.stop()
        self.assertEqual(len(self.calls), 2)

    async def test_old_app(self):
        del self.coord.data["watch_cancel"]
        await self.start()
        self.assertEqual(self.calls, [dict(action="watch", version=self.version)])
        self.assertTrue(self.listener.task.cancelled())

    async def test_offline_app(self):
        await self.start(hang=True)
        self.assertTrue(self.listener.task.cancelled())
