"""Turn-based multi-drone movement scheduler."""
from __future__ import annotations

from collections import Counter
from typing import Dict, List, Optional, Set, Tuple

from .models import Drone, MapData


class Scheduler:
    """Schedule simultaneous moves while respecting zone and link capacities."""

    def __init__(self, map_data: MapData, routes: List[List[str]]) -> None:
        """Create drones and initialize occupancy and transit state."""
        self.map_data = map_data
        self.drones = [
            Drone(index + 1, map_data.start_hub, list(routes[index % len(routes)]))
            for index in range(map_data.nb_drones)
        ]
        self.turn = 0
        self.transit: Dict[str, List[Drone]] = {}

    def _zone_capacity(self, hub_name: str) -> Optional[int]:
        """Get a zone's effective capacity."""
        return self.map_data.hubs[hub_name].capacity

    def _occupancy(self) -> Counter[str]:
        """Count drones currently occupying hubs."""
        return Counter(
            drone.hub for drone in self.drones
            if not drone.delivered and drone.in_flight_to is None
        )

    def _edge_occupancy(self, connection_name: str) -> int:
        """Count drones currently in transit on a connection."""
        return sum(
            1 for drone in self.drones
            if drone.flight_connection == connection_name and drone.in_flight_to is not None
        )

    def _route_next(self, drone: Drone) -> Optional[str]:
        """Return the next hub on a drone's assigned route."""
        if drone.route_index + 1 >= len(drone.route):
            return None
        return drone.route[drone.route_index + 1]

    def _can_reserve_restricted_destination(
        self, destination: str, occupancy: Counter[str]
    ) -> bool:
        """Check whether a restricted-zone arrival slot will be free next turn."""
        capacity = self._zone_capacity(destination)
        if capacity is None:
            return True
        occupied = occupancy[destination]
        if occupied < capacity:
            return True
        occupants = [
            drone for drone in self.drones
            if (not drone.delivered and drone.in_flight_to is None
                and drone.hub == destination)
        ]
        departures = 0
        for occupant in occupants:
            next_hub = self._route_next(occupant)
            if next_hub is not None:
                departures += 1
        return occupied - departures + 1 <= capacity

    def step(self) -> List[str]:
        """Advance one simulation turn and return formatted movements."""
        self.turn += 1
        movements: List[str] = []
        occupancy = self._occupancy()

        # Drones already in restricted transit must arrive now.
        arriving: List[Drone] = []
        for drone in self.drones:
            if drone.in_flight_to is not None:
                drone.flight_remaining -= 1
                if drone.flight_remaining <= 0:
                    arriving.append(drone)

        arrived_this_turn: Set[int] = set()
        for drone in arriving:
            arrived_this_turn.add(drone.drone_id)
            destination = drone.in_flight_to
            if destination is None:
                continue
            drone.hub = destination
            drone.in_flight_to = None
            drone.flight_connection = None
            drone.route_index += 1
            if destination == self.map_data.end_hub:
                drone.delivered = True
            occupancy[destination] += 1
            movements.append(f"{drone.label}-{destination}")

        # Build one desired move per idle drone, preferring those closest to completion.
        candidates: List[Tuple[int, Drone, str, str, int]] = []
        for drone in self.drones:
            if (drone.delivered or drone.in_flight_to is not None
                    or drone.drone_id in arrived_this_turn):
                continue
            destination = self._route_next(drone)
            if destination is None:
                continue
            connection = self.map_data.connection_between(drone.hub, destination)
            cost = self.map_data.hubs[destination].movement_cost
            candidates.append((len(drone.route) - drone.route_index, drone,
                               destination, connection.name, cost))
        candidates.sort(key=lambda item: (item[0], item[1].drone_id))

        accepted: List[Tuple[Drone, str, str, int]] = []
        leaving: Counter[str] = Counter()
        entering: Counter[str] = Counter()
        edge_use: Counter[str] = Counter()
        for _, drone, destination, connection_name, cost in candidates:
            connection = self.map_data.connections[connection_name]
            if self._edge_occupancy(connection_name) + edge_use[connection_name] >= (
                connection.max_link_capacity
            ):
                continue
            if cost == 2:
                if not self._can_reserve_restricted_destination(
                    destination, occupancy
                ):
                    continue
            else:
                capacity = self._zone_capacity(destination)
                if capacity is not None:
                    projected = (
                        occupancy[destination] - leaving[destination]
                        + entering[destination] + 1
                    )
                    if projected > capacity:
                        continue
            accepted.append((drone, destination, connection_name, cost))
            leaving[drone.hub] += 1
            edge_use[connection_name] += 1
            if cost == 1:
                entering[destination] += 1

        # A source zone vacated this turn is available to arrivals in the same turn.
        final_counts = occupancy.copy()
        for source, count in leaving.items():
            final_counts[source] -= count
        valid: List[Tuple[Drone, str, str, int]] = []
        for move in accepted:
            drone, destination, connection_name, cost = move
            capacity = self._zone_capacity(destination)
            if cost == 1 and capacity is not None and final_counts[destination] >= capacity:
                # Reject if a previous accepted move did not actually free sufficient room.
                leaving[drone.hub] -= 1
                continue
            if cost == 1:
                final_counts[destination] += 1
            valid.append(move)

        for drone, destination, connection_name, cost in valid:
            if cost == 2:
                drone.in_flight_to = destination
                drone.flight_connection = connection_name
                drone.flight_remaining = 1
                movements.append(f"{drone.label}-{connection_name}")
            else:
                drone.hub = destination
                drone.route_index += 1
                if destination == self.map_data.end_hub:
                    drone.delivered = True
                movements.append(f"{drone.label}-{destination}")

        return movements

    def run(self, max_turns: int = 10000) -> List[List[str]]:
        """Run until all drones arrive or a deadlock/turn limit is reached."""
        history: List[List[str]] = []
        while not all(drone.delivered for drone in self.drones):
            if self.turn >= max_turns:
                raise RuntimeError("simulation exceeded maximum turn count")
            movements = self.step()
            history.append(movements)
            if not movements and not any(
                drone.in_flight_to is not None for drone in self.drones
            ):
                raise RuntimeError("simulation deadlock: no drones can move")
        return history
