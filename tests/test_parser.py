"""Basic parser tests."""
import unittest

from src.parser import MapParseError, parse_map_text


VALID_MAP = """\
nb_drones: 2
start_hub: start 0 0
hub: middle 1 0 [zone=priority max_drones=2 color=blue]
end_hub: goal 2 0
connection: start-middle [max_link_capacity=2]
connection: middle-goal
"""


class ParserTests(unittest.TestCase):
    """Tests for valid and invalid map input."""

    def test_parse_valid_map(self):
        """Parse a small valid map."""
        result = parse_map_text(VALID_MAP)
        self.assertEqual(result.nb_drones, 2)
        self.assertEqual(result.start_hub, "start")
        self.assertEqual(result.hubs["middle"].zone_type, "priority")

    def test_duplicate_connection(self):
        """Reject duplicate undirected connections."""
        text = VALID_MAP + "connection: goal-middle\n"
        with self.assertRaises(MapParseError):
            parse_map_text(text)

    def test_nb_drones_must_be_first(self):
        """Reject maps where the drone count is not the first declaration."""
        text = VALID_MAP.replace("nb_drones: 2\n", "", 1)
        with self.assertRaisesRegex(MapParseError, "first non-comment line"):
            parse_map_text(text)

    def test_malformed_metadata_is_rejected(self):
        """Reject unclosed metadata blocks."""
        text = VALID_MAP.replace(
            "[zone=priority max_drones=2 color=blue]", "[zone=priority"
        )
        with self.assertRaises(MapParseError):
            parse_map_text(text)

    def test_unknown_zone_type(self):
        """Reject unsupported zone types."""
        text = VALID_MAP.replace("zone=priority", "zone=teleport")
        with self.assertRaises(MapParseError):
            parse_map_text(text)

    def test_start_and_end_capacity_metadata_is_ignored(self):
        """Start/end capacities are ignored, including malformed values."""
        text = VALID_MAP.replace(
            "start_hub: start 0 0", "start_hub: start 0 0 [max_drones=invalid]"
        ).replace(
            "end_hub: goal 2 0", "end_hub: goal 2 0 [max_drones=0]"
        )
        result = parse_map_text(text)
        self.assertIsNone(result.hubs["start"].capacity)
        self.assertIsNone(result.hubs["goal"].capacity)


if __name__ == "__main__":
    unittest.main()
