"""Command-line entry point for Fly-in Drones."""
from __future__ import annotations

import argparse
import sys
from typing import List, Optional

from .parser import MapParseError, parse_map_file
from .simulation import Simulation
from .visualizer import TerminalVisualizer


class CommandLineInterface:
    """Own command-line parsing and application execution."""

    def run(self, argv: Optional[List[str]] = None) -> int:
        """Parse options, execute the simulation and render its output."""
        parser = argparse.ArgumentParser(
            description="Fly-in Drones fleet simulator"
        )
        parser.add_argument("map_file", help="path to a map text file")
        parser.add_argument("--max-turns", type=int, default=10000)
        parser.add_argument("--no-color", action="store_true")
        args = parser.parse_args(argv)
        if args.max_turns <= 0:
            parser.error("--max-turns must be positive")
        try:
            map_data = parse_map_file(args.map_file)
            history = Simulation(map_data).run(max_turns=args.max_turns)
            TerminalVisualizer(map_data, not args.no_color).display(history)
            print(
                f"\nDelivered all {map_data.nb_drones} drones "
                f"in {len(history)} turns."
            )
            return 0
        except (MapParseError, ValueError, RuntimeError) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1


def main(argv: Optional[List[str]] = None) -> int:
    """Run the command-line interface."""
    return CommandLineInterface().run(argv)


if __name__ == "__main__":
    raise SystemExit(main())
