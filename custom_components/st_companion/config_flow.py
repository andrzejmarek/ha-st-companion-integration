"""One setup flow for new installs, discovery and repair."""
import asyncio

from aiohttp import ClientError, ClientTimeout
import voluptuous as vol
from homeassistant.config_entries import ConfigFlow
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import UpdateFailed

from . import DOMAIN, read_snapshot
from .installer import REPOSITORY, SUFFIX, SetupProblem, connect, prepare
from .pairing import challenge, recover, store_key


class Setup(ConfigFlow, domain=DOMAIN):
    VERSION = 1
    _task = None
    _repair = False

    def _options(self, step):
        return self.async_show_menu(
            step_id=step, menu_options=["automatic", "manual"],
            description_placeholders={"repository": REPOSITORY},
        )

    async def async_step_user(self, user_input=None):
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        return self._options("user")

    async def async_step_hassio(self, discovery_info):
        if not discovery_info.slug.endswith(SUFFIX):
            return self.async_abort(reason="app_offline")
        return await self.async_step_user()

    async def async_step_reconfigure(self, user_input=None):
        self._repair = True
        return self._options("reconfigure")

    async def _exchange(self, code, *, automatic=False):
        root = self.hass.config.config_dir
        host, cipher, nonce, body = challenge(code)
        route = "pair-auto" if automatic else "pair"
        session = async_get_clientsession(self.hass)
        try:
            async with session.post(
                f"http://{host}:8101/{route}", data=body, allow_redirects=False,
                timeout=ClientTimeout(total=3 if automatic else 10)
            ) as response:
                if response.status != 200 or not 1 <= (response.content_length or 0) <= 1024:
                    raise ValueError
                key = recover(cipher, nonce, await response.read())
        except ClientError:
            raise ConnectionError from None
        snapshot = await self.hass.async_add_executor_job(read_snapshot, root, key)
        if snapshot["hostname"] != host:
            raise ValueError
        await self.hass.async_add_executor_job(store_key, root, key)

    async def _automatic(self):
        if "hassio" not in self.hass.config.components:
            return "unsupported"
        try:
            from homeassistant.components.hassio import get_supervisor_client
            from aiohasupervisor.models.addons import StoreAddRepository
            from aiohasupervisor.exceptions import SupervisorError
        except ImportError:
            return "unsupported"
        stage = "store"
        try:
            async with asyncio.timeout(900):
                client = get_supervisor_client(self.hass)
                info = await prepare(client, StoreAddRepository)
                stage = "unavailable"
                if not self._repair:
                    try:
                        snapshot = await self.hass.async_add_executor_job(
                            read_snapshot, self.hass.config.config_dir)
                    except UpdateFailed:
                        pass
                    else:
                        if snapshot["hostname"] == info.hostname:
                            return "finish"
                await connect(client, info, self._exchange)
                return "finish"
        except SetupProblem as err:
            return str(err)
        except (SupervisorError, ClientError, TimeoutError, ConnectionError,
                UpdateFailed, ValueError, KeyError, RuntimeError, AttributeError, TypeError):
            return stage
        except OSError:
            return "save_error"

    async def async_step_automatic(self, user_input=None):
        if self._task is None:
            self._task = self.hass.async_create_task(self._automatic())
        if not self._task.done():
            return self.async_show_progress(
                step_id="automatic", progress_action="automatic", progress_task=self._task)
        task, self._task = self._task, None
        return self.async_show_progress_done(next_step_id=await task)

    async def async_step_store(self, user_input=None):
        return self._options("store")

    async def async_step_conflict(self, user_input=None):
        return self._options("conflict")

    async def async_step_unavailable(self, user_input=None):
        return self._options("unavailable")

    async def async_step_legacy(self, user_input=None):
        return self._options("legacy")

    async def async_step_unsupported(self, user_input=None):
        return self._options("unsupported")

    async def async_step_save_error(self, user_input=None):
        return self._options("save_error")

    async def async_step_finish(self, user_input=None):
        if self._repair:
            return self.async_update_reload_and_abort(self._get_reconfigure_entry(), data_updates={})
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title="ST Companion", data={})

    async def async_step_manual(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                await self._exchange(user_input["code"])
            except (ConnectionError, TimeoutError, UpdateFailed):
                errors["base"] = "app_offline"
            except (ValueError, KeyError, TypeError):
                errors["base"] = "invalid_code"
            except OSError:
                errors["base"] = "save_failed"
            else:
                return await self.async_step_finish()
        return self.async_show_form(
            step_id="manual", errors=errors,
            data_schema=vol.Schema({vol.Required("code"): selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
            )}),
        )
