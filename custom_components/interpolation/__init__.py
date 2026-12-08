"""The Interpolation integration."""
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device import async_entity_id_to_device_id
from homeassistant.helpers.helper_integration import async_handle_source_entity_changes

from .const import CONF_SOURCE_ENTITY, PLATFORMS


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Interpolation from a config entry."""
    source_entity = entry.options[CONF_SOURCE_ENTITY]

    def set_source_entity(source_entity_id: str) -> None:
        """Follow the source entity when its entity ID changes."""
        hass.config_entries.async_update_entry(
            entry, options={**entry.options, CONF_SOURCE_ENTITY: source_entity_id}
        )
        hass.config_entries.async_schedule_reload(entry.entry_id)

    entry.async_on_unload(
        async_handle_source_entity_changes(
            hass,
            helper_config_entry_id=entry.entry_id,
            set_source_entity_id_or_uuid=set_source_entity,
            source_device_id=async_entity_id_to_device_id(hass, source_entity),
            source_entity_id_or_uuid=source_entity,
        )
    )

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
