"""Manage the authenticated local snapshot poll with the config entry."""
import asyncio
import logging
import secrets

from homeassistant.exceptions import HomeAssistantError

_LOGGER = logging.getLogger(__name__)
STOP_TIMEOUT = 1.5


class SnapshotWatch:
    def __init__(self, hass, coordinator, rpc):
        self.hass = hass
        self.coordinator = coordinator
        self.rpc = rpc
        self.pending = None
        self.stopping = False
        self.task = None

    async def stop(self):
        """Let the app complete the open response before HA closes its socket."""
        self.stopping = True
        task = self.task
        if task is None or task.done():
            return
        try:
            if self.pending:
                async with asyncio.timeout(STOP_TIMEOUT):
                    await self.rpc(self.hass, action="unwatch", watch_id=self.pending)
                    await asyncio.shield(task)
        except (HomeAssistantError, TimeoutError, OSError) as err:
            _LOGGER.debug("Snapshot poll shutdown interrupted (%s)", type(err).__name__)
        finally:
            # Older app, failed notification, idle retry or a poll still connecting.
            if not task.done():
                task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    async def run(self):
        """Never make a SmartThings request here."""
        retry = 1
        coordinator = self.coordinator
        while not self.stopping:
            try:
                version = coordinator.data.get("version")
                if not version:
                    await asyncio.sleep(10)
                    continue
                fields = {}
                if coordinator.data.get("watch_cancel") is True:
                    self.pending = fields["watch_id"] = secrets.token_hex(16)
                try:
                    current = await self.rpc(self.hass, action="watch", version=version, **fields)
                finally:
                    self.pending = None
                if self.stopping:
                    return
                if not isinstance(current, str) or len(current) != 24:
                    raise ValueError("Invalid snapshot version")
                if current != version and current != coordinator.data.get("version"):
                    await coordinator.async_refresh()
                    if not coordinator.last_update_success or coordinator.data.get("version") == version:
                        raise ValueError("No newer snapshot")
                retry = 1
            except (HomeAssistantError, ValueError, OSError, TimeoutError) as err:
                if self.stopping:
                    return
                _LOGGER.debug("Local snapshot notifications unavailable (%s)", type(err).__name__)
                await asyncio.sleep(retry)
                retry = min(30, 2 * retry)
