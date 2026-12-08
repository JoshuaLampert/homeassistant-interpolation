"""Constants for the Interpolation integration."""

from homeassistant.const import Platform

DOMAIN = "interpolation"
PLATFORMS = [Platform.SENSOR]

CONF_SOURCE_ENTITY = "source_entity"
CONF_X_VALUES = "x_values"
CONF_Y_VALUES = "y_values"
CONF_BOUNDARY_CONDITION = "boundary_condition"

# Only used in config entries, where the data points are stored as (x, y) pairs
CONF_DATA_POINTS = "data_points"
CONF_X = "x"
CONF_Y = "y"

DEFAULT_NAME = "Interpolation"
DEFAULT_BOUNDARY_CONDITION = "not-a-knot"

# Valid boundary condition types for cubic spline
BOUNDARY_CONDITIONS = ["not-a-knot", "periodic", "clamped", "natural"]
