# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Working agreements

- The user is the primary coder on this project and wants to practice. Claude's role is debugging help and
  guidance: diagnose problems, point at the relevant lines, and discuss tradeoffs and fix directions — but leave
  the implementation to the user unless they explicitly ask for code.

## Project

GridWorldSearch: a tkinter app where the user places start/end/wall cells on a 25x25 grid (defined in `UI.py`:
`row = col = 25`, `cell_size = 20`) and runs pathfinding algorithms (BFS, DFS, Dijkstra) that visualise their
progress live on the canvas. Python 3.14 via `.venv`; only dependency is numpy (`requirements.txt`, used by tests).

## Commands

Run from the project root (imports depend on it being the working directory):

```bash
.venv/Scripts/python.exe UI.py                          # run the app
.venv/Scripts/python.exe -m unittest discover -t . -s testcases -p "*_tests.py" -v   # all tests
.venv/Scripts/python.exe -m unittest testcases.backend_tests.TestBackend.test_grid_size -v  # single test
```

`unittest discover` needs `-p "*_tests.py"`: the default pattern is `test*.py` (prefix), but the test files end
with `_tests.py` (suffix), so without the pattern discovery finds 0 tests. `testcases/__init__.py` marks the
directory as a regular package — without it, discovery refuses the start directory ("not importable"). Tests are
plain `unittest` (pytest is not installed) and fully headless — no test creates a `tk.Tk()`.

## Architecture

MVC-ish split; every layer talks to the others through `Node` objects and `(row, col)` tuple keys:

- **Model**: `grid_backend.py` (`GridBackEnd`) stores nodes in a dict keyed by `(row, col)` tuples
  (`self.grid[i, j]`), not a 2D array. `node.py` (`Node`) holds `state`, `weight` (hardcoded to 1), `position`,
  and four pre-linked neighbour pointers built at grid construction. `node_state.py` (`NodeState`) is the state
  enum (OFF/WALL/START/END/FRONTIER/CHECKED/SHORTEST) that drives everything.
- **View**: `grid_frontend.py` (`GridFrontEnd`) draws canvas rectangles and maps `(row, col)` -> canvas item id.
- **Controller**: `grid_connect.py` (`GridController`) owns the state->colour map and `update_node()`, which
  writes the new state to the backend and recolours the frontend cell in one call. **All visual updates from
  algorithms go through this** — algorithms never touch the canvas directly. It also has `reset_grid()` (used by
  the Reset button) — note it takes `(row, col, state)` and iterates `range(row)`/`range(col)` itself.
- **UI.py**: entry point; wires the three above together, handles clicks, and runs algorithms via the `bfs()`,
  `dfs()`, `djk()` wrappers. The "Start" button is hardcoded to `djk()`; the BFS/DFS wrappers have no button yet.
  Click semantics are strictly ordered: 1st click = START, 2nd = END, subsequent clicks on OFF cells = WALL.
  Clicking the cell that was the START turns it into the END, so no START exists after that — only Reset Grid
  restores selection (start and END can never share a cell).

### Algorithms (`SearchAlgorithms/`)

Each algorithm class takes `(controller, start, end)` and mutates node states via the controller as it searches,
so the user watches FRONTIER -> CHECKED -> SHORTEST appear. All three return `None` today — planned future work
is for each to return a `bool` status (True = path found) so the UI can surface the outcome (status label or
`messagebox.showwarning` when no path exists).

`SearchAlgorithms/A_Star.py` is an empty stub — planned next algorithm.

Shared logic lives in `SearchAlgorithms/helper_functions.py`:

- `is_start_or_end(node)` / `is_checked_or_wall(node)` — state predicates used by the searches.
- `visit_neighbours(controller, node, queue, came_from)` — expands the 4-neighbourhood, painting FRONTIER and
  recording `came_from[n] = node`, then appends to the caller-provided `queue` (a plain `list[Node]`; BFS pops
  from the front, DFS from the back).
- `get_path_from_camefrom(came_from, shortest_path, node)` — recursive reconstruction from end back to start,
  appending into the caller-provided `shortest_path` list.
- `path(controller, shortest_path)` — reverses the list and paints SHORTEST.

`came_from` is a plain dict keyed by Node identity (Node defines no `__hash__`/`__eq__`).

### Tests (`testcases/`)

- `backend_tests.py`, `helper_functions_tests.py`, `bfs_tests.py` — unittest suites over the model, helpers, and
  BFS.
- `fake_controller.py` — shared `FakeController`: mirrors `GridController.update_node`'s state mutation on the
  backend (so the searches' FRONTIER/WALL/CHECKED checks work) while skipping the canvas and debug print, and
  records every update so tests can assert on the painted history. Algorithm tests build their own small grids
  (`GridBackEnd(5, 5)` etc.) — they don't depend on the app's 25x25.

## Gotchas

- Coordinate mapping is transposed from intuition: `GridFrontEnd` places cell `(i, j)` at x=`i*cell_size`,
  y=`j*cell_size`, and UI click handling computes `row = event.x // cell_size`. "Row" is the x-axis.
- Neighbour pointer naming is misleading: `next_up` points to `grid[i, j-1]` and `next_left` to `grid[i-1, j]`
  (i.e. they step backwards along each axis). The linking is consistent 4-neighbourhood, just named oddly.
- `SearchAlgorithms/dijkstra.py` uses a lazy-deletion heap (`(distance, count, node)` tuples, tie-break counter,
  stale entries skipped after pop), relaxation with distance comparison, early break when END pops, and a guard
  so an unreachable END prints "No path found" instead of raising `KeyError`. It paints CHECKED before the
  stale-entry check (harmless under the min-heap invariant, but check-first is the conventional order).
- `depth_first_search.py` has a known TODO: it "over-searches" around the END when reconstructing the path.
- The `print(updated_colour)` in `grid_connect.py:update_node` floods the console by design for now — it's a
  temporary debug aid the user will remove on project completion, not a bug to clean up.