"""Custom graph operations; no graph libraries are used."""
from __future__ import annotations

import heapq
from typing import Dict, List, Optional, Set, Tuple

from .models import MapData


class Graph:
    """Graph algorithms over the map's hubs and connections."""

    def __init__(self, map_data: MapData) -> None:
        """Create a graph view over parsed map data."""
        self.map_data = map_data

    def reachable(self) -> bool:
        """Return whether the end hub can be reached from the start hub."""
        start = self.map_data.start_hub
        visited: Set[str] = {start}
        queue: List[str] = [start]
        while queue:
            current = queue.pop(0)
            if current == self.map_data.end_hub:
                return True
            for neighbor in self.map_data.hubs[current].neighbors:
                if neighbor not in visited and self.map_data.hubs[neighbor].zone_type != "blocked":
                    visited.add(neighbor)
                    queue.append(neighbor)
        return False

    def shortest_path(self, source: str, target: str) -> List[str]:
        """Find a minimum movement-cost route, preferring priority hubs."""
        distances: Dict[str, float] = {name: float("inf") for name in self.map_data.hubs}
        previous: Dict[str, Optional[str]] = {name: None for name in self.map_data.hubs}
        distances[source] = 0.0
        heap: List[Tuple[float, str]] = [(0.0, source)]
        while heap:
            distance, current = heapq.heappop(heap)
            if distance != distances[current]:
                continue
            if current == target:
                break
            for neighbor in self.map_data.hubs[current].neighbors:
                hub = self.map_data.hubs[neighbor]
                if hub.zone_type == "blocked":
                    continue
                priority_bonus = 0.15 if hub.zone_type == "priority" else 0.0
                candidate = distance + hub.movement_cost - priority_bonus
                if candidate < distances[neighbor]:
                    distances[neighbor] = candidate
                    previous[neighbor] = current
                    heapq.heappush(heap, (candidate, neighbor))
        if distances[target] == float("inf"):
            return []
        route: List[str] = []
        cursor: Optional[str] = target
        while cursor is not None:
            route.append(cursor)
            cursor = previous[cursor]
        route.reverse()
        return route

    def candidate_paths(self, source: str, target: str, limit: int = 1000) -> List[List[str]]:
        """Enumerate bounded loop-free paths and sort by movement cost."""
        found: List[List[str]] = []
        stack: List[Tuple[str, List[str]]] = [(source, [source])]
        while stack and len(found) < limit:
            current, path = stack.pop()
            if current == target:
                found.append(path)
                continue
            neighbors = sorted(self.map_data.hubs[current].neighbors, reverse=True)
            for neighbor in neighbors:
                hub = self.map_data.hubs[neighbor]
                if neighbor not in path and hub.zone_type != "blocked":
                    stack.append((neighbor, path + [neighbor]))
        found.sort(key=self._path_cost)
        return found

    def _path_cost(self, path: List[str]) -> float:
        """Calculate weighted movement cost for a candidate path."""
        cost = 0.0
        for name in path[1:]:
            hub = self.map_data.hubs[name]
            cost += hub.movement_cost
            if hub.zone_type == "priority":
                cost -= 0.15
            if hub.capacity is not None:
                cost += 0.15 / hub.capacity
        for first, second in zip(path, path[1:]):
            connection = self.map_data.connection_between(first, second)
            cost += 0.2 / connection.max_link_capacity
        return cost
