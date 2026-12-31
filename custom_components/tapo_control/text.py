from homeassistant.components.text import TextEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, LOGGER
from .tapo.entities import TapoEntity


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    entry = hass.data[DOMAIN][config_entry.entry_id]
    if entry["controller"].isKLAP:
        return

    entity = TapoStreamOverlayText(entry, hass)
    await entity.async_update()
    if entity.available:
        entry["entities"].append({"entity": entity, "entry": entry})
        async_add_entities([entity])


class TapoStreamOverlayText(TextEntity, TapoEntity):
    _attr_entity_category = EntityCategory.CONFIG
    _attr_has_entity_name = True
    _attr_translation_key = "stream_overlay_text"
    _attr_icon = "mdi:text-box-outline"
    _attr_native_max = 15
    _attr_should_poll = False
    name = TextEntity.name

    def __init__(self, entry, hass):
        TapoEntity.__init__(self, entry, "Stream Overlay Text")
        self._hass = hass

    async def async_update(self):
        try:
            osd = await self._hass.async_add_executor_job(self._controller.getOsd)
            label = osd["OSD"]["label_info"][0]["label_info_1"]
            self._attr_native_value = (
                label.get("text", "") if label["enabled"] == "on" else ""
            )
        except Exception as err:
            LOGGER.debug("Could not read stream overlay text: %s", err)
            self._attr_available = False
        else:
            self._attr_available = True

    async def async_set_value(self, value: str) -> None:
        label = {"enabled": "on" if value else "off"}
        if value:
            label["text"] = value

        await self._hass.async_add_executor_job(
            self._controller.performRequest,
            {"method": "set", "OSD": {"label_info_1": label}},
        )
        self._attr_native_value = value
        self.async_write_ha_state()
