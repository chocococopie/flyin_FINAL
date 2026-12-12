"""Run the nine required maps and report turn counts."""
from pathlib import Path
from typing import Dict

from src.parser import parse_map_file
from src.simulation import Simulation

TARGETS: Dict[str, int] = {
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


def main() -> int:
    """Execute every required benchmark and print pass/fail status."""
    failed = 0
    for path in sorted(Path("maps").glob("**/*.txt")):
        if path.name not in TARGETS:
            continue
        try:
            turns = len(Simulation(parse_map_file(str(path))).run())
            target = TARGETS[path.name]
            passed = turns <= target * 1.25
            status = "PASS" if passed else "FAIL"
            print(f"{status:4} {path.name:28} {turns:3} turns (target {target})")
            failed += not passed
        except (ValueError, RuntimeError) as exc:
            print(f"FAIL {path.name:28} ERROR: {exc}")
            failed += 1
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
