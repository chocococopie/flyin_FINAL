*This project has been created as part of the 42 curriculum by \<login1\>.*

# Fly-in Drones

## Description

**Fly-in Drones** is a Python project that simulates a fleet of autonomous drones navigating through a network of connected zones.

The objective is to transport all drones from a starting hub to a destination hub in the smallest possible number of simulation turns while respecting movement rules, zone capacities, connection capacities, and different zone types.

The network is represented as an undirected graph. Each zone represents a location, and each connection represents a possible route between two locations.

The project implements its own graph structure and pathfinding algorithms without using external graph libraries such as NetworkX or graphlib.

The simulation supports:

- Multiple drones moving simultaneously.
- Multiple possible routes between the starting and destination hubs.
- Zone occupancy and connection capacity restrictions.
- Restricted zones that require two turns to enter.
- Priority zones that receive preferential treatment during pathfinding.
- Blocked zones that cannot be entered.
- Strategic movement scheduling to reduce waiting time and avoid congestion.
- Terminal visualization of drone movements and zone information.

## Features

- Custom object-oriented graph implementation.
- Custom pathfinding algorithms.
- Weighted route selection based on zone types.
- Multi-drone movement scheduling.
- Zone and connection capacity management.
- Map parsing with validation and descriptive errors.
- Colored terminal visualization.
- Unit tests and performance benchmarks.
- Command-line execution with optional color output.

## Instructions

### Requirements

- Python 3.10 or later.
- pip.
- Make.

### Installation

Clone the repository:

```bash
git clone <repository-url>
cd fly-in-drones
```

Create a virtual environment:

```bash
python3.10 -m venv .venv
```

Activate it:

**macOS / Linux:**

```bash
source .venv/bin/activate
```

Install the project dependencies:

```bash
make install
```

### Execution

Run the default example:

```bash
make run
```

Run a specific map:

```bash
python3 -m src.main maps/easy/01_linear_path.txt
```

Run a more challenging map:

```bash
python3 -m src.main maps/hard/01_maze_nightmare.txt
```

Disable terminal colors:

```bash
python3 -m src.main maps/hard/01_maze_nightmare.txt --no-color
```

Limit the maximum number of simulation turns:

```bash
python3 -m src.main maps/hard/01_maze_nightmare.txt --max-turns 50
```

### Makefile Commands

| Command | Description |
|---|---|
| `make install` | Install project dependencies. |
| `make run` | Run the default simulation. |
| `make debug` | Run the program using Python's debugger. |
| `make clean` | Remove temporary files and caches. |
| `make lint` | Run Flake8 and mypy checks. |
| `make lint-strict` | Run stricter code quality checks. |
| `make benchmarks` | Execute performance benchmarks. |

### Testing

Run the unit tests:

```bash
python3 -m unittest discover -s tests -v
```

Run the benchmark suite:

```bash
python3 benchmarks.py
```

The project includes nine mandatory benchmark maps covering easy, medium, and hard scenarios.

The reference performance targets are:

| Map | Optimal turns |
|---|---:|
| Linear path | 4 |
| Simple fork | 4 |
| Basic capacity | 4 |
| Dead end trap | 8 |
| Circular loop | 10 |
| Priority puzzle | 6 |
| Maze nightmare | 13 |
| Capacity hell | 16 |
| Ultimate challenge | 26 |

The current implementation has achieved the reference turn count on all nine benchmark maps in the local test runs.

## Map Format

Maps are represented using a text-based format.

Each map starts with the number of drones, followed by the start hub, end hub, other hubs, and connections.

Example:

```text
nb_drones: 5

start_hub: hub 0 0 [color=green]
end_hub: goal 10 10 [color=yellow]

hub: roof1 3 4 [zone=restricted color=red]
hub: roof2 6 2 [zone=normal color=blue]
hub: corridorA 4 3 [zone=priority color=green max_drones=2]
hub: tunnelB 7 4 [zone=normal color=red]
hub: obstacleX 5 5 [zone=blocked color=gray]

connection: hub-roof1
connection: hub-corridorA
connection: roof1-roof2
connection: roof2-goal
connection: corridorA-tunnelB [max_link_capacity=2]
connection: tunnelB-goal
```

### Zone Types

| Type | Description |
|---|---|
| `normal` | Standard zone. Entering costs one turn. |
| `restricted` | Entering costs two turns. |
| `priority` | Standard one-turn movement, but preferred during pathfinding. |
| `blocked` | Cannot be entered or used as part of a route. |

### Capacity Constraints

- `max_drones` defines the maximum number of drones allowed in a zone simultaneously.
- `max_link_capacity` defines the maximum number of drones allowed to traverse a connection simultaneously.
- The start and end hubs have unlimited capacity.
- If no capacity is specified, the default capacity is one.

Connections are bidirectional.

## Algorithm and Implementation Strategy

### 1. Graph Representation

The network is implemented using a custom graph data structure.

Zones are represented as vertices, while connections are represented as undirected edges.

Each zone stores information such as:

- Its name and coordinates.
- Its type.
- Its optional color.
- Its maximum occupancy capacity.

Each connection stores its endpoints and traversal capacity.

The graph is implemented without external graph-processing libraries.

### 2. Map Parsing and Validation

The parser reads the map file and converts its declarations into structured Python objects.

It validates:

- The number of drones.
- The existence of exactly one starting and one destination hub.
- Unique zone names.
- Valid integer coordinates.
- Valid zone types.
- Positive capacity values.
- Connection references and duplicate connections.
- Metadata syntax.

Invalid maps produce descriptive errors rather than allowing the simulation to proceed with inconsistent data.

### 3. Pathfinding

The project uses custom graph traversal and shortest-path algorithms.

**Breadth-First Search (BFS)** is used for graph reachability checks.

**Dijkstra's algorithm** is used to calculate weighted routes. The weights account for movement costs associated with destination zones, while priority zones receive preferential treatment.

A custom depth-first search (DFS) enumerates candidate simple paths, with a limit on the number of paths considered.

The simulation evaluates candidate routes and selects route combinations for distributing drones across the network.

### 4. Drone Distribution

Instead of assigning every drone to the same shortest route, the simulation evaluates alternative route distributions.

It considers combinations of candidate paths and distributes drones between selected routes.

This helps reduce congestion when multiple routes are available and improves the overall throughput of the network.

### 5. Turn-Based Scheduling

The scheduler manages drone movements turn by turn.

During each turn, it considers:

- The current position of each drone.
- The next zone in its assigned route.
- Available zone capacity.
- Available connection capacity.
- Drones already in transit.
- Whether another drone is expected to leave a zone during the same turn.

Normal and priority zones require one turn to enter. Restricted zones require two turns, with the drone occupying the corresponding connection during transit.

Blocked zones are excluded from valid routes.

The scheduler attempts to coordinate simultaneous movements while respecting the network's capacity constraints.

### 6. Optimization Strategy

The implementation uses a heuristic approach rather than exhaustive global optimization.

It evaluates a limited set of candidate routes and route distributions, then simulates their performance to select a schedule.

This approach balances route quality, drone distribution, and computational cost.

The algorithm is designed to work with different network topologies, including linear paths, forks, loops, bottlenecks, and more complex mazes.

## Visual Representation

The project provides terminal-based visual feedback.

At the beginning of the simulation, the terminal displays the zones and their types.

During execution, each turn displays the movements performed by the drones.

Where color metadata is available and supported by the terminal visualizer, colors are used to make zone information easier to distinguish.

The visualization helps users:

- Follow the progress of individual drones.
- Understand how multiple drones move simultaneously.
- Identify the zones being used.
- Observe how the simulation progresses from start to destination.
- Understand the final number of turns required.

The `--no-color` option provides a plain-text alternative.

## Example Execution

Run the hard maze benchmark:

```bash
python3 -m src.main maps/hard/01_maze_nightmare.txt
```

Example output:

```text
Zones: start(normal) | maze_a1(normal) | maze_a2(normal) |
maze_b1(normal) | maze_b2(normal) | maze_c1(normal) |
maze_c2(normal) | dead_end1(normal) | dead_end2(normal) |
dead_end3(normal) | trap_loop1(restricted) |
trap_loop2(restricted) | bottleneck(normal) |
final_stretch1(priority) | final_stretch2(priority) |
final_stretch3(priority) | goal(normal)

Turn  1: D1-maze_a1(normal) D2-maze_a1(normal)
Turn  2: D1-maze_a2(normal) D3-maze_a1(normal)
Turn  3: D1-maze_c2(normal) D2-maze_a2(normal)
Turn  4: D1-bottleneck(normal) D2-maze_c2(normal)
Turn  5: D1-final_stretch2(priority)
Turn  6: D1-goal(normal)

...

Delivered all 8 drones in 13 turns.
```

The output above is abbreviated for readability. The complete simulation prints every turn.

### Actual Benchmark Results

The following results were obtained during local execution:

| Benchmark | Achieved turns | Reference turns |
|---|---:|---:|
| Linear path | 4 | 4 |
| Simple fork | 4 | 4 |
| Basic capacity | 4 | 4 |
| Dead end trap | 8 | 8 |
| Circular loop | 10 | 10 |
| Priority puzzle | 6 | 6 |
| Maze nightmare | 13 | 13 |
| Capacity hell | 16 | 16 |
| Ultimate challenge | 26 | 26 |

All nine mandatory benchmark targets were achieved in the recorded test run.

## Project Structure

```text
fly-in-drones/
│
├── src/
│   ├── __init__.py
│   ├── graph.py
│   ├── main.py
│   ├── models.py
│   ├── parser.py
│   ├── scheduler.py
│   ├── simulation.py
│   └── visualizer.py
│
├── tests/
│   ├── test_parser.py
│   └── test_benchmarks.py
│
├── maps/
│   ├── easy/
│   ├── medium/
│   ├── hard/
│   └── challenger/
│
├── benchmarks.py
├── Makefile
├── requirements.txt
├── .flake8
└── README.md
```

## Resources

The following resources were useful for understanding the concepts and implementation:

- [Python Documentation](https://docs.python.org/3/) — Python language reference.
- [Python `collections` Documentation](https://docs.python.org/3/library/collections.html) — Data structures useful for graph traversal.
- [Python `heapq` Documentation](https://docs.python.org/3/library/heapq.html) — Priority queues used in shortest-path algorithms.
- [Breadth-First Search](https://en.wikipedia.org/wiki/Breadth-first_search) — Graph traversal.
- [Depth-First Search](https://en.wikipedia.org/wiki/Depth-first_search) — Graph traversal and path enumeration.
- [Dijkstra's Algorithm](https://en.wikipedia.org/wiki/Dijkstra%27s_algorithm) — Weighted shortest-path calculation.
- [Flake8 Documentation](https://flake8.pycqa.org/) — Python style checking.
- [mypy Documentation](https://mypy.readthedocs.io/) — Static type checking.

### AI Usage

AI tools, including ChatGPT, were used as development assistance during this project.

They were used for:

- Understanding and breaking down the project requirements.
- Discussing graph algorithms, pathfinding, and scheduling strategies.
- Assisting with debugging and identifying potential implementation issues.
- Improving map parsing and input validation.
- Developing and refining the command-line interface and terminal visualization.
- Reviewing test results and helping interpret errors.
- Structuring and documenting the project in this README.

The AI was used as an assistant, not as a replacement for understanding or evaluating the implementation. The project was tested locally using the provided unit tests and benchmark maps.

The developer remains responsible for understanding the algorithms, implementation decisions, and code presented in this repository.