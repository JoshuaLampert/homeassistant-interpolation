"""Test the Interpolation sensor."""
import pytest
from pytest_homeassistant.common import MockConfigEntry

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.setup import async_setup_component

from custom_components.interpolation.const import DOMAIN

ENTITY_ID = "sensor.calibrated"


@pytest.fixture
def config_entry(hass: HomeAssistant) -> MockConfigEntry:
    """Return an Interpolation config entry for y = x^2."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Calibrated",
        options={
            "name": "Calibrated",
            "source_entity": "sensor.raw",
            "data_points": [{"x": x, "y": x**2} for x in (0.0, 1.0, 2.0, 3.0)],
            "boundary_condition": "not-a-knot",
        },
    )
    entry.add_to_hass(hass)
    return entry


async def test_yaml(hass: HomeAssistant) -> None:
    """Test that the YAML configuration keeps working."""
    hass.states.async_set("sensor.raw", "1.5")
    assert await async_setup_component(
        hass,
        "sensor",
        {
            "sensor": {
                "platform": DOMAIN,
                "name": "Calibrated",
                "source_entity": "sensor.raw",
                "x_values": [0, 1, 2, 3],
                "y_values": [0, 1, 4, 9],
            }
        },
    )
    await hass.async_block_till_done()
    assert float(hass.states.get(ENTITY_ID).state) == pytest.approx(2.25)


async def test_config_entry(hass: HomeAssistant, config_entry: MockConfigEntry) -> None:
    """Test state updates and unloading of a config entry."""
    hass.states.async_set("sensor.raw", "1.5")
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    assert float(hass.states.get(ENTITY_ID).state) == pytest.approx(2.25)

    hass.states.async_set("sensor.raw", "2.5")
    await hass.async_block_till_done()
    assert float(hass.states.get(ENTITY_ID).state) == pytest.approx(6.25)

    hass.states.async_set("sensor.raw", "unavailable")
    await hass.async_block_till_done()
    assert hass.states.get(ENTITY_ID).state == "unavailable"

    assert await hass.config_entries.async_unload(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.NOT_LOADED


async def test_source_entity_changes(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    device_registry: dr.DeviceRegistry,
    entity_registry: er.EntityRegistry,
) -> None:
    """Test that the sensor follows the device and entity ID of its source."""
    source_entry = MockConfigEntry()
    source_entry.add_to_hass(hass)
    device = device_registry.async_get_or_create(
        config_entry_id=source_entry.entry_id, identifiers={("test", "device")}
    )
    entity_registry.async_get_or_create(
        "sensor",
        "test",
        "unique",
        config_entry=source_entry,
        device_id=device.id,
        suggested_object_id="raw",
    )
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    entity_id = entity_registry.async_get_entity_id(
        "sensor", DOMAIN, config_entry.entry_id
    )
    assert entity_registry.async_get(entity_id).device_id == device.id

    entity_registry.async_update_entity("sensor.raw", new_entity_id="sensor.renamed")
    await hass.async_block_till_done()
    assert config_entry.options["source_entity"] == "sensor.renamed"
    hass.states.async_set("sensor.renamed", "1.5")
    await hass.async_block_till_done()
    assert float(hass.states.get(entity_id).state) == pytest.approx(2.25)

    entity_registry.async_update_entity("sensor.renamed", device_id=None)
    await hass.async_block_till_done()
    assert entity_registry.async_get(entity_id).device_id is None
