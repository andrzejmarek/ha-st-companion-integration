from homeassistant.config_entries import ConfigFlow
from homeassistant.helpers.update_coordinator import UpdateFailed
from . import DOMAIN,read_snapshot

class Setup(ConfigFlow,domain=DOMAIN):
    VERSION=1
    async def async_step_user(self,user_input=None):
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        try:
            await self.hass.async_add_executor_job(read_snapshot, self.hass.config.config_dir)
        except UpdateFailed:
            return self.async_abort(reason="app_offline")
        return self.async_create_entry(title="ST Companion",data={})
