"""
Validated map data for the drone simulation.
"""

from enum import Enum
from pydantic import BaseModel, PositiveInt, field_validator


class ZoneTypes(str, Enum):
    """Movement rules supported by the map format."""

    NORMAL = "normal"
    RESTRICTED = "restricted"
    PRIORITY = "priority"
    BLOCKED = "blocked"


class Zone(BaseModel):
    """
    Represent a hub with a default capacity of one drone.
    Start and end hubs have unlimited capacity (max_drones=None).
    """

    name: str
    x: int
    y: int
    zone_type: ZoneTypes = ZoneTypes.NORMAL
    color: str | None = None
    max_drones: PositiveInt | None = 1

    @field_validator("name")
    @classmethod
    def validate_name(cls, name: str) -> str:
        """Require one hub name without dashes or whitespace."""
        if not name or "-" in name or any(c.isspace() for c in name):
            raise ValueError("expected a single word without dashes")
        return name

    @field_validator("color")
    @classmethod
    def validate_color(cls, color: str | None) -> str | None:
        """Accept any single-word color."""
        if color is None:
            return None
        if not color or any(c.isspace() for c in color):
            raise ValueError("expected a single word")
        return color


class Connection(BaseModel):
    """A bidirectional link between named hubs."""

    zone_first: str
    zone_next: str
    max_link_capacity: PositiveInt = 1


class NetworkGraph(BaseModel):
    """All hubs indexed by name, including the two endpoints."""

    nb_drones: PositiveInt
    start_hub: str
    end_hub: str
    hubs: dict[str, Zone]
    connections: list[Connection]

    @property
    def other_hubs(self) -> dict[str, Zone]:
        """
        Return the intermediate hubs only.
        """
        result: dict[str, Zone] = {}

        for name, hub in self.hubs.items():
            if name not in (self.start_hub, self.end_hub):
                result[name] = hub
        return result
