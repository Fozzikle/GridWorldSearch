ok# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

GridWorldSearch: a tkinter app where the user places start/end/wall cells on a 20x20 grid and runs pathfinding
algorithms (BFS, DFS, Dijkstra) that visualise their progress live on the canvas. Python 3.14 via `.venv`;
only dependency is numpy (used by tests).

## Commands

Run from the project root (imports depend on it being the working directory):

```bash
.venv/Scripts/python.exe UI.py                          # run the app
.venv/Scripts/python.exe -m unittest discover -t . -s testcases -v   # all tests
.venv/Scripts/python.exe -m unittest testcases.backend_tests.TestBackend.test_grid_size -v  # single test
```

Tests are plain `unittest` (pytest is not installed). Note `testcases/bfs_tests.py` and parts of the UI create a
real `tk.Tk()` at import/class-definition time, so they need a display.

## Architecture

MVC-ish split; every layer talks to the others through `Node` objects and `(row, col)` tuple keys:

- **Model**: `grid_backend.py` (`GridBackEnd`) stores nodes in a dict keyed by `(row, col)` tuples
  (`self.grid[i, j]`), not a 2D array. `node.py` (`Node`) holds `state`, `weight`, `position`, and four
  pre-linked neighbour pointers built at grid construction. `node_state.py` (`NodeState`) is the state enum
  (OFF/WALL/START/END/FRONTIER/CHECKED/SHORTEST) that drives everything.
- **View**: `grid_frontend.py` (`GridFrontEnd`) draws canvas rectangles and maps `(row, col)` -> canvas item id.
- **Controller**: `grid_connect.py` (`GridController`) owns the state->colour map and `update_node()`, which
  writes the new state to the backend and recolours the frontend cell in one call. **All visual updates from
  algorithms go through this** — algorithms never touch the canvas directly.
- **UI.py**: entry point; wires the three above together, handles clicks (first click = START, second = END,
  subsequent = WALL), and runs the selected algorithm. The "Start" button is currently hardcoded to Dijkstra.

### Algorithms (`SearchAlgorithms/`)

Each algorithm class takes `(controller, start, end)` and mutates node states via the controller as it searches,
so the user watches FRONTIER -> CHECKED -> SHORTEST appear. Shared logic lives in
`SearchAlgorithms/helper_functions.py`: `visit_neighbours` (expand + record `came_from`),
`get_path_from_camefrom` (recursive path reconstruction from end back to start), and `path` (reverses the list and
paints SHORTEST). `came_from` is a plain dict keyed by Node identity (Node defines no `__hash__`/`__eq__`).

Imports: root-level modules are imported flat (`from grid_connect import ...`), while algorithm modules use
`from SearchAlgorithms.helper_functions import ...`. There are no `__init__.py` files — this works because the
project root is on `sys.path` (namespace packages); keep running commands from the root.

### Gotchas

- Coordinate mapping is transposed from intuition: `GridFrontEnd` places cell `(i, j)` at x=`i*cell_size`,
  y=`j*cell_size`, and UI click handling computes `row = event.x // cell_size`. "Row" is the x-axis.
- Neighbour pointer naming is misleading: `next_up` points to `grid[i, j-1]` and `next_left` to `grid[i-1, j]`
  (i.e. they step backwards along each axis). The linking is consistent 4-neighbourhood, just named oddly.
- `SearchAlgorithms/dijkstra.py` is a work in progress (~91% per commit history): the `distance` dict, tie-breaking
  counter in the heap, and `get_path_from_camefrom_djk` are unfinished, and there is dead code after `return`.
- `temp.py` is an unrelated scratch file (practice problem), not part of the app.