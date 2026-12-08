"""Test the Interpolation config and options flow."""
from typing import Any

import pytest
from pytest_homeassistant.common import MockConfigEntry

from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er

from custom_components.interpolation.const import DOMAIN

ENTITY_ID = "sensor.calibrated"
USER_INPUT = {
    "name": "Calibrated",
    "source_entity": "sensor.raw",
    # Deliberately not sorted by x
    "data_points": [{"x": 2, "y": 4}, {"x": 0, "y": 0}, {"x": 1.5, "y": 2.25}],
    "boundary_condition": "not-a-knot",
    "unit_of_measurement": "°C",
}
OPTIONS = {
    **USER_INPUT,
    "data_points": [{"x": 0.0, "y": 0.0}, {"x": 1.5, "y": 2.25}, {"x": 2.0, "y": 4.0}],
}


async def _submit_user_step(
    hass: HomeAssistant, user_input: dict[str, Any]
) -> dict[str, Any]:
    """Start a config flow and submit the form."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    return await hass.config_entries.flow.async_configure(result["flow_id"], user_input)


async def test_user_flow(hass: HomeAssistant) -> None:
    """Test that the flow creates a working sensor from unsorted data points."""
    hass.states.async_set("sensor.raw", "1")
    result = await _submit_user_step(hass, USER_INPUT)
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Calibrated"
    assert result["options"] == OPTIONS

    # Not-a-knot with three points reproduces the parabola y = x^2
    state = hass.states.get(ENTITY_ID)
    assert float(state.state) == pytest.approx(1)
    assert state.attributes["unit_of_measurement"] == "°C"


async def test_user_flow_registry_id(
    hass: HomeAssistant, entity_registry: er.EntityRegistry
) -> None:
    """Test that an entity registry ID is resolved to the entity ID."""
    source = entity_registry.async_get_or_create(
        "sensor", "test", "unique", suggested_object_id="raw"
    )
    result = await _submit_user_step(hass, {**USER_INPUT, "source_entity": source.id})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["options"]["source_entity"] == "sensor.raw"


@pytest.mark.parametrize(
    ("invalid_input", "error"),
    [
        ({"data_points": []}, "not_enough_data_points"),
        ({"data_points": [{"x": 0, "y": 0}]}, "not_enough_data_points"),
        (
            {"data_points": [{"x": 1, "y": 0}, {"x": 1.0, "y": 2}]},
            "duplicate_x_values",
        ),
        ({"boundary_condition": "periodic"}, "not_periodic"),
    ],
)
async def test_user_flow_errors(
    hass: HomeAssistant, invalid_input: dict[str, Any], error: str
) -> None:
    """Test that invalid input shows an error and can be corrected."""
    result = await _submit_user_step(hass, {**USER_INPUT, **invalid_input})
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": error}

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], USER_INPUT
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_options_flow(hass: HomeAssistant) -> None:
    """Test that changed options are applied to the sensor right away."""
    hass.states.async_set("sensor.raw", "1")
    hass.states.async_set("input_number.other", "5")
    entry = MockConfigEntry(domain=DOMAIN, title="Calibrated", options=OPTIONS)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    new_options = {
        "source_entity": "input_number.other",
        "data_points": [{"x": 0.0, "y": 0.0}, {"x": 10.0, "y": 100.0}],
        "boundary_condition": "natural",
    }
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["step_id"] == "init"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], new_options
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    # The unit was left empty and is therefore removed
    assert entry.options == {"name": "Calibrated", **new_options}
    state = hass.states.get(ENTITY_ID)
    assert float(state.state) == pytest.approx(50)
    assert "unit_of_measurement" not in state.attributes
