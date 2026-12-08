"""Config flow for the Interpolation integration."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.const import CONF_NAME, CONF_UNIT_OF_MEASUREMENT
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.schema_config_entry_flow import (
    SchemaCommonFlowHandler,
    SchemaConfigFlowHandler,
    SchemaFlowError,
    SchemaFlowFormStep,
)
from homeassistant.helpers.selector import (
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    ObjectSelector,
    ObjectSelectorConfig,
    ObjectSelectorField,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
)

from .const import (
    BOUNDARY_CONDITIONS,
    CONF_BOUNDARY_CONDITION,
    CONF_DATA_POINTS,
    CONF_SOURCE_ENTITY,
    CONF_X,
    CONF_Y,
    DEFAULT_BOUNDARY_CONDITION,
    DEFAULT_NAME,
    DOMAIN,
)

COORDINATE_FIELD = ObjectSelectorField(
    required=True,
    selector=NumberSelector(
        NumberSelectorConfig(mode=NumberSelectorMode.BOX, step="any")
    ),
)

OPTIONS_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_SOURCE_ENTITY): EntitySelector(
            EntitySelectorConfig(domain=["sensor", "number", "input_number", "counter"])
        ),
        vol.Required(CONF_DATA_POINTS): ObjectSelector(
            ObjectSelectorConfig(
                fields={CONF_X: COORDINATE_FIELD, CONF_Y: COORDINATE_FIELD},
                multiple=True,
                label_field=CONF_X,
                description_field=CONF_Y,
                translation_key=CONF_DATA_POINTS,
            )
        ),
        vol.Required(
            CONF_BOUNDARY_CONDITION, default=DEFAULT_BOUNDARY_CONDITION
        ): SelectSelector(
            SelectSelectorConfig(
                options=BOUNDARY_CONDITIONS,
                mode=SelectSelectorMode.DROPDOWN,
                translation_key=CONF_BOUNDARY_CONDITION,
            )
        ),
        vol.Optional(CONF_UNIT_OF_MEASUREMENT): TextSelector(),
    }
)

CONFIG_SCHEMA = vol.Schema(
    {vol.Required(CONF_NAME, default=DEFAULT_NAME): TextSelector()}
).extend(OPTIONS_SCHEMA.schema)


async def validate_input(
    handler: SchemaCommonFlowHandler, user_input: dict[str, Any]
) -> dict[str, Any]:
    """Validate the user input and sort the data points by x value."""
    points = sorted(
        (float(point[CONF_X]), float(point[CONF_Y]))
        for point in user_input[CONF_DATA_POINTS]
    )
    if len(points) < 2:
        raise SchemaFlowError("not_enough_data_points")
    if len({x for x, _ in points}) != len(points):
        raise SchemaFlowError("duplicate_x_values")
    if (
        user_input[CONF_BOUNDARY_CONDITION] == "periodic"
        and points[0][1] != points[-1][1]
    ):
        raise SchemaFlowError("not_periodic")

    return {
        **user_input,
        # The selector also accepts entity registry IDs, the sensor needs an entity ID
        CONF_SOURCE_ENTITY: er.async_validate_entity_id(
            er.async_get(handler.parent_handler.hass), user_input[CONF_SOURCE_ENTITY]
        ),
        CONF_DATA_POINTS: [{CONF_X: x, CONF_Y: y} for x, y in points],
    }


class InterpolationConfigFlowHandler(SchemaConfigFlowHandler, domain=DOMAIN):
    """Handle a config or options flow for Interpolation."""

    config_flow = {
        "user": SchemaFlowFormStep(CONFIG_SCHEMA, validate_user_input=validate_input)
    }
    options_flow = {
        "init": SchemaFlowFormStep(OPTIONS_SCHEMA, validate_user_input=validate_input)
    }
    options_flow_reloads = True

    @callback
    def async_config_entry_title(self, options: Mapping[str, Any]) -> str:
        """Return config entry title."""
        return options[CONF_NAME]
