from homeassistant.components.media_player import MediaPlayerEntity,MediaPlayerEntityFeature as F,MediaPlayerState as S
from .native import Native,register

FEATURES={"switch":F.TURN_ON|F.TURN_OFF,"audioVolume":F.VOLUME_SET,"audioMute":F.VOLUME_MUTE,
          "source":F.SELECT_SOURCE,"play":F.PLAY,"pause":F.PAUSE,"stop":F.STOP}

async def async_setup_entry(hass,entry,async_add_entities):
    register(entry,async_add_entities,"media_player",Player)

class Player(Native,MediaPlayerEntity):
    @property
    def supported_features(self):
        result=F(0)
        for key in self.spec.get("features",[]):result|=FEATURES.get(key,F(0))
        return result

    @property
    def state(self):
        v=self.value or {}
        if v.get("power")=="off":return S.OFF
        return {"playing":S.PLAYING,"play":S.PLAYING,"paused":S.PAUSED,"pause":S.PAUSED}.get(v.get("playback"),S.IDLE)

    @property
    def source(self):return (self.value or {}).get("source")
    @property
    def source_list(self):return list(self.spec.get("sources",{}))
    @property
    def volume_level(self):
        v=(self.value or {}).get("volume")
        return float(v)/100 if v is not None else None
    @property
    def is_volume_muted(self):return (self.value or {}).get("mute")

    async def async_turn_on(self):await self.send(["switch",True])
    async def async_turn_off(self):await self.send(["switch",False])
    async def async_set_volume_level(self,volume):await self.send(["audioVolume",round(volume*100)])
    async def async_mute_volume(self,mute):await self.send(["audioMute",mute])
    async def async_select_source(self,source):await self.send(["source",source])
    async def async_media_play(self):await self.send(["play",None])
    async def async_media_pause(self):await self.send(["pause",None])
    async def async_media_stop(self):await self.send(["stop",None])
