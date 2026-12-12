"""Regression tests for the shipped benchmark maps."""
import unittest
from pathlib import Path

from src.parser import parse_map_file
from src.simulation import Simulation


class BenchmarkTests(unittest.TestCase):
    """Ensure all mandatory maps meet their published turn thresholds."""

    TARGETS = {
        "01_linear_path.txt": 4,
        "02_simple_fork.txt": 4,
        "03_basic_capacity.txt": 4,
        "01_dead_end_trap.txt": 8,
        "02_circular_loop.txt": 10,
        "03_priority_puzzle.txt": 6,
        "01_maze_nightmare.txt": 13,
        "02_capacity_hell.txt": 16,
        "03_ultimate_challenge.txt": 26,
    }

    def test_all_required_maps_meet_threshold(self):
        """Run each required map and check its 1.25x turn limit."""
        base = Path(__file__).resolve().parents[1] / "maps"
        for map_path in base.glob("**/*.txt"):
            if map_path.name not in self.TARGETS:
                continue
            with self.subTest(map_name=map_path.name):
                turns = len(Simulation(parse_map_file(str(map_path))).run())
                target = self.TARGETS[map_path.name]
                self.assertLessEqual(turns, target * 1.25)


if __name__ == "__main__":
    unittest.main()
