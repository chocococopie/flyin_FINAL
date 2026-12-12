"""High-level simulation orchestration."""
from __future__ import annotations

from typing import List

from .graph import Graph
from .models import MapData
from .scheduler import Scheduler


class Simulation:
    """Plan routes and execute the drone fleet simulation."""

    def __init__(self, map_data: MapData) -> None:
        """Initialize graph analysis and scheduler."""
        self.map_data = map_data
        self.graph = Graph(map_data)

    def choose_routes(self) -> List[List[str]]:
        """Select up to two useful routes with distinct approach corridors."""
        paths = self.graph.candidate_paths(
            self.map_data.start_hub, self.map_data.end_hub, limit=1000
        )
        if not paths:
            raise ValueError("unsolvable map: no path connects start to end")
        selected = [paths[0]]
        first = paths[0]
        for candidate in paths[1:]:
            common_prefix = 0
            for left, right in zip(first, candidate):
                if left != right:
                    break
                common_prefix += 1
            if common_prefix >= min(len(first), len(candidate)) - 1:
                continue
            common_suffix = 0
            for left, right in zip(reversed(first), reversed(candidate)):
                if left != right:
                    break
                common_suffix += 1
            # A different approach is useful when paths only merge near the goal.
            if common_suffix <= 2:
                selected.append(candidate)
                break
        return selected

    def _path_score(self, path: List[str]) -> float:
        """Estimate route cost including restricted zones and bottlenecks."""
        score = 0.0
        for hub_name in path[1:]:
            hub = self.map_data.hubs[hub_name]
            score += hub.movement_cost
            if hub.zone_type == "priority":
                score -= 0.15
            if hub.capacity is not None:
                score += 0.15 / hub.capacity
        for first, second in zip(path, path[1:]):
            connection = self.map_data.connection_between(first, second)
            score += 0.2 / connection.max_link_capacity
        return score

    def _interleaved_assignment(
        self, first_route: List[str], second_route: List[str], first_count: int
    ) -> List[List[str]]:
        """Spread route assignments across launch order to avoid route clumping."""
        second_count = self.map_data.nb_drones - first_count
        assignment: List[List[str]] = []
        first_used = 0
        second_used = 0
        total = self.map_data.nb_drones
        for index in range(total):
            expected_first = (index + 1) * first_count / total
            if first_used < first_count and (
                second_used >= second_count or first_used < expected_first
            ):
                assignment.append(first_route)
                first_used += 1
            else:
                assignment.append(second_route)
                second_used += 1
        return assignment

    def run(self, max_turns: int = 10000) -> List[List[str]]:
        """Execute the simulation and return turn-by-turn output."""
        if not self.graph.reachable():
            raise ValueError("unsolvable map: start and end are disconnected")
        routes = self.choose_routes()
        if len(routes) == 1:
            return Scheduler(self.map_data, routes).run(max_turns=max_turns)
        best_history: List[List[str]] = []
        best_turns = float("inf")
        for first_count in range(self.map_data.nb_drones + 1):
            assignment = self._interleaved_assignment(
                routes[0], routes[1], first_count
            )
            try:
                history = Scheduler(self.map_data, assignment).run(max_turns=max_turns)
            except RuntimeError:
                continue
            if len(history) < best_turns:
                best_history = history
                best_turns = len(history)
        if not best_history:
            raise RuntimeError("no valid drone route assignment found")
        return best_history
