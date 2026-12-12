"""Parser for Fly-in Drones map files."""
from __future__ import annotations

import re
from typing import Dict

from .models import Connection, Hub, MapData

META_RE = re.compile(r"\[([^\]]*)\]")
HUB_RE = re.compile(r"^(start_hub|end_hub|hub):\s+(\S+)\s+(-?\d+)\s+(-?\d+)(.*)$")
CONNECTION_RE = re.compile(r"^connection:\s*(\S+)-(\S+)(.*)$")
ALLOWED_TYPES = {"normal", "blocked", "restricted", "priority"}


class MapParseError(ValueError):
    """Raised when a map file is malformed."""


def _metadata(raw: str, line_number: int) -> Dict[str, str]:
    """Parse optional key=value metadata."""
    if not raw:
        return {}
    if (
        not raw.startswith("[")
        or not raw.endswith("]")
        or raw.count("[") != 1
        or raw.count("]") != 1
    ):
        raise MapParseError(f"line {line_number}: malformed metadata block")
    result: Dict[str, str] = {}
    body = raw[1:-1].strip()
    if not body:
        raise MapParseError(f"line {line_number}: empty metadata block")
    if body:
        for token in body.split():
            if "=" not in token:
                raise MapParseError(f"line {line_number}: invalid metadata token {token!r}")
            key, value = token.split("=", 1)
            if not key or not value or key in result:
                raise MapParseError(f"line {line_number}: invalid or duplicate metadata {token!r}")
            result[key] = value
    return result


def parse_map_text(content: str) -> MapData:
    """Parse map text and return a validated MapData object."""
    hubs: Dict[str, Hub] = {}
    connections: Dict[str, Connection] = {}
    drone_count = 0
    start_name = ""
    end_name = ""
    saw_drone_count = False

    meaningful_lines = [
        (number, raw.split("#", 1)[0].strip())
        for number, raw in enumerate(content.splitlines(), start=1)
    ]
    meaningful_lines = [(number, line) for number, line in meaningful_lines if line]
    if not meaningful_lines or not meaningful_lines[0][1].startswith("nb_drones:"):
        first_line = meaningful_lines[0][0] if meaningful_lines else 1
        raise MapParseError(
            f"line {first_line}: first non-comment line must define nb_drones"
        )

    for line_number, line in meaningful_lines:
        if not line:
            continue
        if line.startswith("nb_drones:"):
            if saw_drone_count:
                raise MapParseError(f"line {line_number}: duplicate nb_drones")
            value = line.partition(":")[2].strip()
            try:
                drone_count = int(value)
            except ValueError as exc:
                raise MapParseError(f"line {line_number}: nb_drones must be an integer") from exc
            if drone_count <= 0:
                raise MapParseError(f"line {line_number}: nb_drones must be positive")
            saw_drone_count = True
            continue

        hub_match = HUB_RE.match(line)
        if hub_match:
            kind_text, name, x_text, y_text, metadata_text = hub_match.groups()
            if "-" in name or " " in name:
                raise MapParseError(
                    f"line {line_number}: hub names cannot contain dashes or spaces"
                )
            if name in hubs:
                raise MapParseError(f"line {line_number}: duplicate hub {name!r}")
            metadata = _metadata(metadata_text.strip(), line_number)
            unknown = set(metadata) - {"zone", "color", "max_drones"}
            if unknown:
                raise MapParseError(f"line {line_number}: unknown hub metadata {sorted(unknown)}")
            zone_type = metadata.get("zone", "normal")
            if zone_type not in ALLOWED_TYPES:
                raise MapParseError(f"line {line_number}: invalid zone type {zone_type!r}")
            kind = "start" if kind_text == "start_hub" else (
                "end" if kind_text == "end_hub" else "hub"
            )
            capacity = 1
            if kind == "hub":
                try:
                    capacity = int(metadata.get("max_drones", "1"))
                except ValueError as exc:
                    raise MapParseError(
                        f"line {line_number}: max_drones must be an integer"
                    ) from exc
                if capacity <= 0:
                    raise MapParseError(
                        f"line {line_number}: max_drones must be positive"
                    )
            hubs[name] = Hub(
                name=name, x=int(x_text), y=int(y_text),
                zone_type=zone_type, color=metadata.get("color"),
                max_drones=capacity, kind=kind
            )
            if kind == "start":
                if start_name:
                    raise MapParseError(f"line {line_number}: multiple start hubs")
                start_name = name
            elif kind == "end":
                if end_name:
                    raise MapParseError(f"line {line_number}: multiple end hubs")
                end_name = name
            continue

        connection_match = CONNECTION_RE.match(line)
        if connection_match:
            first, second, metadata_text = connection_match.groups()
            if first == second:
                raise MapParseError(f"line {line_number}: self-connections are not allowed")
            if first not in hubs or second not in hubs:
                raise MapParseError(
                    f"line {line_number}: connection references an undefined hub"
                )
            metadata = _metadata(metadata_text.strip(), line_number)
            unknown = set(metadata) - {"max_link_capacity"}
            if unknown:
                raise MapParseError(
                    f"line {line_number}: unknown connection metadata {sorted(unknown)}"
                )
            try:
                capacity = int(metadata.get("max_link_capacity", "1"))
            except ValueError as exc:
                raise MapParseError(
                    f"line {line_number}: max_link_capacity must be an integer"
                ) from exc
            if capacity <= 0:
                raise MapParseError(f"line {line_number}: max_link_capacity must be positive")
            key = tuple(sorted((first, second)))
            connection_name = f"{key[0]}-{key[1]}"
            if connection_name in connections:
                raise MapParseError(f"line {line_number}: duplicate connection")
            connections[connection_name] = Connection(
                connection_name, first, second, capacity
            )
            hubs[first].neighbors.add(second)
            hubs[second].neighbors.add(first)
            continue

        raise MapParseError(f"line {line_number}: unrecognized or malformed statement")

    if not saw_drone_count:
        raise MapParseError("missing nb_drones declaration")
    if not start_name or not end_name:
        raise MapParseError("map must contain exactly one start_hub and one end_hub")
    if hubs[start_name].zone_type == "blocked" or hubs[end_name].zone_type == "blocked":
        raise MapParseError("start and end hubs cannot be blocked")
    if not connections:
        raise MapParseError("map must contain at least one connection")
    return MapData(drone_count, start_name, end_name, hubs, connections)


def parse_map_file(path: str) -> MapData:
    """Read and parse a map file, reporting file errors clearly."""
    try:
        with open(path, "r", encoding="utf-8") as map_file:
            return parse_map_text(map_file.read())
    except OSError as exc:
        raise MapParseError(f"cannot read map file {path!r}: {exc}") from exc


class MapParser:
    """Object-oriented facade for map parsing and validation."""

    def parse_text(self, content: str) -> MapData:
        """Parse map text."""
        return parse_map_text(content)

    def parse_file(self, path: str) -> MapData:
        """Read and parse a map file."""
        return parse_map_file(path)
