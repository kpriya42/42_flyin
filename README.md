
*This project has been created as part of the 42 curriculum by kri-*

# Description

Fly-in routes a fleet of drones through a network of hubs while respecting
travel times, hub occupancy and link capacities. Watch the simulation in
Pygame or print the movements one turn per line.

# Instructions
### Requirements

- Python 3.10 or later
- `pydantic`, `pygame-ce` (graphical mode), `flake8` and `mypy` (linting), all listed in
  `requirements.txt`

### Tools Installation

```bash
make install        # creates flyinenv and installs requirements.txt
```

### Program Execution

```bash
make run                                   # opens the GUI map menu (maps from maps/)
make run ARGS=maps/hard/02_capacity_hell.txt
make run ARGS="--headless maps/easy/01_linear_path.txt"
```

### Other Make rules

```bash
make lint           # flake8 + mypy with the mandatory flags
make lint-strict    # flake8 + mypy --strict
make clean-venv     # removes the virtual environment folder
make clean          # removes venv, __pycache__, .mypy_cache, *.pyc
```

### Maps

The maps provided with the subject are included in the repository, in
`maps/`, grouped by difficulty:

```text
maps/
├── easy/          01_linear_path, 02_simple_fork, 03_basic_capacity
├── medium/        01_dead_end_trap, 02_circular_loop, 03_priority_puzzle
├── hard/          01_maze_nightmare, 02_capacity_hell, 03_ultimate_challenge
└── challenger/    01_the_impossible_dream
```

The GUI menu lists every `.txt` file found anywhere under `maps/`, so you
can add your own maps there (subfolders are fine). A map stored somewhere else
can still be run by passing its path directly (see below).

#### Map file format:

```text
nb_drones: 5

start_hub: hub 0 0 [color=green]
end_hub: goal 10 10 [color=yellow]
hub: roof1 3 4 [zone=restricted color=red]
hub: corridorA 4 3 [zone=priority color=green max_drones=2]
hub: obstacleX 5 5 [zone=blocked color=gray]
connection: hub-roof1
connection: hub-corridorA
connection: corridorA-goal [max_link_capacity=2]
# comments start with '#'
```

### Output

For the example above, all five drones take the only route to the goal.
The first link admits one drone per turn.

```text
D1-corridorA
D1-goal D2-corridorA
D2-goal D3-corridorA
D3-goal D4-corridorA
D4-goal D5-corridorA
D5-goal
```

Waiting drones are omitted. A move like `D1-start-roof1` means D1 is on
the link to restricted hub roof1. The next line must contain `D1-roof1`.

# Implementation and Algorithms

1. `ConfigParser` in `parser.py` reads the map line by line, validates the
   drone count, hubs, connections and metadata, and returns a `NetworkGraph`.
   If validation fails, it raises `ParseError` with the line number and cause.

2. `Pathfinder` builds a bidirectional adjacency list excluding blocked hubs.
   Breadth-first search detects disconnected maps before scheduling.



# Visualization

![viz](assets/pygame_viz.png)
Running `make run` opens a pygame window.

- Choose a map and click **Show Simulation**. The same button pauses,
resumes and replays the simulation.

- The footer tracks turns and deliveries.

- Hover over a hub for its type, capacity and occupancy. Counts group drones at a hub, and an icon on a link shows restricted transit.

- Thicker links indicate higher capacity.

- Escape closes the dropdown or exits the preview.

# Resources

- [Python deque](https://docs.python.org/3/library/collections.html#collections.deque) for BFS in pathfinder
- [pygame documentation](https://www.pygame.org/docs/)
- [Frozetset Python](https://www.geeksforgeeks.org/python/frozenset-in-python/)
- [Pydantic Validators](https://pydantic.dev/docs/validation/dev/concepts/validators/)
- [Property decorators in Python](https://www.geeksforgeeks.org/python/python-property-decorator-property/)