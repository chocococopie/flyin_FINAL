"""Color-aware terminal visualization of drone movements and zone states."""
from __future__ import annotations

from typing import Dict, List

from .models import MapData


class TerminalVisualizer:
    """Display zone metadata and the movement list for every simulation turn."""

    COLORS: Dict[str, str] = {
        "black": "\033[30m", "red": "\033[31m", "green": "\033[32m",
        "yellow": "\033[33m", "blue": "\033[34m", "magenta": "\033[35m",
        "cyan": "\033[36m", "white": "\033[37m", "gray": "\033[90m",
        "grey": "\033[90m",
    }
    RESET = "\033[0m"

    def __init__(self, map_data: MapData, use_color: bool = True) -> None:
        """Initialize the renderer with map metadata and color preference."""
        self.map_data = map_data
        self.use_color = use_color

    def _format_hub(self, name: str) -> str:
        """Format a hub name with its configured terminal color."""
        hub = self.map_data.hubs[name]
        label = f"{name}({hub.zone_type})"
        color = self.COLORS.get((hub.color or "").lower())
        if self.use_color and color:
            return f"{color}{label}{self.RESET}"
        return label

    def display(self, history: List[List[str]]) -> None:
        """Print the zone legend and the exact movement tokens per turn."""
        print("Zones: " + " | ".join(
            self._format_hub(name) for name in self.map_data.hubs
        ))
        for turn, movements in enumerate(history, start=1):
            rendered: List[str] = []
            for token in movements:
                drone, destination = token.split("-", 1)
                if destination in self.map_data.hubs:
                    destination = self._format_hub(destination)
                rendered.append(f"{drone}-{destination}")
            print(f"Turn {turn:>3}: {' '.join(rendered)}")
