"""Pair with the local app from the standard Home Assistant setup form."""
import asyncio

from aiohttp import ClientError, ClientTimeout
import voluptuous as vol
from homeassistant.config_entries import ConfigFlow
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import UpdateFailed

from . import DOMAIN, read_snapshot
from .pairing import challenge, recover, store_key


class Setup(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        return await self._pair("user", user_input)

    async def async_step_reconfigure(self, user_input=None):
        return await self._pair("reconfigure", user_input)

    async def _pair(self, step, user_input):
        errors = {}
        root = self.hass.config.config_dir
        if step == "user" and user_input is None:
            try:
                await self.hass.async_add_executor_job(read_snapshot, root)
            except UpdateFailed:
                pass
            else:
                return self.async_create_entry(title="ST Companion", data={})
        if user_input is not None:
            try:
                host, cipher, nonce, body = challenge(user_input["code"])
                session = async_get_clientsession(self.hass)
                async with session.post(
                    f"http://{host}:8101/pair", data=body, allow_redirects=False,
                    timeout=ClientTimeout(total=10)
                ) as response:
                    if response.status != 200 or not 1 <= (response.content_length or 0) <= 1024:
                        raise ValueError
                    key = recover(cipher, nonce, await response.read())
                snapshot = await self.hass.async_add_executor_job(read_snapshot, root, key)
                if snapshot["hostname"] != host:
                    raise ValueError
                await self.hass.async_add_executor_job(store_key, root, key)
            except (ClientError, asyncio.TimeoutError, UpdateFailed):
                errors["base"] = "app_offline"
            except (ValueError, KeyError, TypeError):
                errors["base"] = "invalid_code"
            except OSError:
                errors["base"] = "save_failed"
            else:
                if step == "reconfigure":
                    return self.async_update_reload_and_abort(self._get_reconfigure_entry(), data_updates={})
                return self.async_create_entry(title="ST Companion", data={})
        return self.async_show_form(
            step_id=step, errors=errors,
            data_schema=vol.Schema({vol.Required("code"): selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
            )}),
        )
