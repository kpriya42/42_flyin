
*This project has been created as part of the 42 curriculum by kri-*

# Description 

# Instructions
### Requirements

- Python 3.10 or later
- `pygame` (graphical mode), `flake8` and `mypy` (linting), all listed in
  `requirements.txt`

### Tools Installation

```bash
make install        # creates .venv and installs requirements.txt
```

### Program Execution

```bash
make run                                   # opens the GUI map menu (maps from src/maps/)
make run MAP=src/tests/02_capacity_hell.txt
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
`src/maps/`, grouped by difficulty:

```text
src/maps/
├── easy/          01_linear_path, 02_simple_fork, 03_basic_capacity
├── medium/        01_dead_end_trap, 02_circular_loop, 03_priority_puzzle
├── hard/          01_maze_nightmare, 02_capacity_hell, 03_ultimate_challenge
└── challenger/    01_the_impossible_dream
```

The GUI menu lists every `.txt` file found anywhere under `src/maps/`, so you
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

ToDO:
write about the output on the terminal

# Algo & Implementation Statergy
Precalculate some paths so that its not recalculated every turn

# Visualization

Run `make run` and choose a file from the top dropdown, or open a map
directly with `make run ARGS=maps/easy/02_simple_fork.txt`.
The preview shows turn zero. One drone icon and a count represent the
fleet at the start. Hover over a hub to see its name, type, capacity
and occupancy. Thicker links indicate higher capacity (up to four).
Press Escape to dismiss the dropdown or exit the preview.

# Resources 
