"""Core domain models for the Fly-in Drones simulator."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set


@dataclass
class Hub:
    """A zone in the drone network."""
    name: str
    x: int
    y: int
    zone_type: str = "normal"
    color: Optional[str] = None
    max_drones: int = 1
    kind: str = "hub"
    neighbors: Set[str] = field(default_factory=set)

    @property
    def movement_cost(self) -> int:
        """Return the number of turns required to enter this hub."""
        return 2 if self.zone_type == "restricted" else 1

    @property
    def capacity(self) -> Optional[int]:
        """Return occupancy limit; start and end hubs are unlimited."""
        if self.kind in ("start", "end"):
            return None
        return self.max_drones


@dataclass
class Connection:
    """A bidirectional link between two hubs."""
    name: str
    hub_a: str
    hub_b: str
    max_link_capacity: int = 1

    def other(self, hub_name: str) -> str:
        """Return the opposite endpoint of this connection."""
        if hub_name == self.hub_a:
            return self.hub_b
        if hub_name == self.hub_b:
            return self.hub_a
        raise ValueError(f"{hub_name!r} is not an endpoint of {self.name!r}")

    def connects(self, first: str, second: str) -> bool:
        """Return whether this connection joins the supplied hubs."""
        return {first, second} == {self.hub_a, self.hub_b}


@dataclass
class MapData:
    """Parsed map and simulation configuration."""
    nb_drones: int
    start_hub: str
    end_hub: str
    hubs: Dict[str, Hub]
    connections: Dict[str, Connection]

    def connection_between(self, first: str, second: str) -> Connection:
        """Find the connection joining two adjacent hubs."""
        for connection in self.connections.values():
            if connection.connects(first, second):
                return connection
        raise ValueError(f"No connection between {first!r} and {second!r}")


@dataclass
class Drone:
    """Mutable state for one drone."""
    drone_id: int
    hub: str
    route: List[str]
    route_index: int = 0
    in_flight_to: Optional[str] = None
    flight_connection: Optional[str] = None
    flight_remaining: int = 0
    delivered: bool = False

    @property
    def label(self) -> str:
        """Return the display identifier."""
        return f"D{self.drone_id}"
