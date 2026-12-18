# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Working agreements

- The user is the primary coder on this project and wants to practice. Claude's role is debugging help and
  guidance: diagnose problems, point at the relevant lines, and discuss tradeoffs and fix directions — but leave
  the implementation to the user unless they explicitly ask for code.

## Project

GridWorldSearch: a tkinter app where the user places start/end/wall cells on a 25x25 dark-themed grid (defined in
`ui/app.py`: `ROWS = COLS = 25`, `CELL_SIZE = 20`) and runs pathfinding algorithms (BFS, DFS, Dijkstra, A*,
Greedy) whose progress animates on a two-pane layout — canvas left, `InfoPanel` right. Python 3.14 via `.venv`;
only dependency is numpy (`requirements.txt`, used by tests).

## Commands

Run from the project root (imports depend on it being the working directory):

```bash
.venv/Scripts/python.exe main.py                          # run the app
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
  (`self.grid[i, j]`), not a 2D array. `node.py` (`Node`) holds `state`, `weight` (defaults to 1; the G key
  randomises it 1-9 via `ui/terrain.py`'s `assign_weights`, and the controller paints OFF cells with weight > 1 in
  the terrain colour), `position`,
  and four pre-linked neighbour pointers built at grid construction. `node_state.py` (`NodeState`) is the state
  enum (OFF/WALL/START/END/FRONTIER/CHECKED/SHORTEST) that drives everything.
- **View**: `grid_frontend.py` (`GridFrontEnd`) draws canvas rectangles and maps `(row, col)` -> canvas item id.
  `set_state(row, col, colour, state=None)` is the single draw entry point: it recolours the rectangle and manages
  the S/G lettering (a per-cell text item created/reconfigured/deleted as cells become or leave START/END;
  `_LETTERS = {START: "S", END: "G"}`).
- **Controller**: `grid_connect.py` (`GridController`) owns the dark-palette state->colour map and
  `update_node()`, which writes the new state to the backend and recolours the frontend cell in one call.
  **All visual updates from algorithms go through this** — algorithms never touch the canvas directly.
  `_colour_for()` additionally returns the terrain colour (`#9a7040`) for OFF cells with `weight > 1`. It also
  has `reset_grid()` (used by the R-key reset) — note it takes `(row, col, state)` and iterates
  `range(row)`/`range(col)` itself.
- **UI.py**: a thin entry point only — `from ui.app import App`, then construct `App` and call
  `app.root.mainloop()`. All application logic lives in the `ui/` package below.
- **ui/** — the app package (no `__init__.py`; regular imports via the project root on the path):
  - `ui/app.py` — `App` owns the `tk.Tk` root, the 25x25 canvas, the `RecordingController`, and the
    `InfoPanel`; defines `ROWS = COLS = 25`, `CELL_SIZE = 20`, the `HEURISTICS` cycle, and the five
    `bfs()/dfs()/djk()/a_star()/greedy()` wrappers (`_dispatch` maps keys 1-5; a_star/greedy pass
    `heuristic=self._heuristic_fn`). **Record-then-replay**: `_run()` clears previous results, saves all node
    states, runs the algorithm synchronously with `recording = True` (timed with `time.perf_counter()`, wrapped
    in try/except so the UI survives a failed run), restores states for log-touched cells only, then replays the
    event log via `root.after()` ticks (REPLAY_TICK_S=0.03, carry-based steps, SPEED_MIN/MAX/DEFAULT = 1/400/30).
    Replay tracks live stats (expanded, frontier_max, path_length) and infers the outcome from the log —
    `_found = any(SHORTEST entry)`, shown as "Path found"/"No path" in the panel status (no messagebox).
  - `ui/panel.py` — `InfoPanel(tk.Frame)`, the fixed-width (340px) dark right-hand panel: algorithm title +
    status, static algorithm info (heuristic row hidden for algorithms without heuristics), live stats, colour
    legend, keyboard controls. Driven only via `set_algorithm(key)`, `set_stats(stats)`, `set_heuristic(name)`,
    `set_status(status)`; "no path" colours NEGATIVE, "found" POSITIVE.
  - `ui/recording.py` — `RecordingController(GridController)`: a `recording` flag plus an `event_log` of
    `(row, col, new_state)` tuples. While recording it mutates backend state only (no canvas); otherwise it
    delegates to `super().update_node`. Imports no tkinter, so it is headless-testable.
  - `ui/terrain.py` — headless helpers over a `GridBackEnd`: `generate_maze(grid, start, end, rng=None)` carves a
    perfect maze (recursive backtracker, rooms at odd,odd coords — 12x12 on a 25x25 grid), snaps
    start/end to rooms via `_snap_to_room`, nudges END off START, stamps START/END, and returns the snapped
    positions; `assign_weights(grid, rng=None)` sets `node.weight` 1-9 on non-WALL cells (WALL keeps 1).
  - `ui/algorithm_info.py` — `ALGORITHMS` dict keyed 1-5 (BFS=1, DFS=2, Dijkstra=3, A*=4, Greedy=5; 6-9 reserved),
    each with name/complexity/frontier/description/heuristics (`None` for BFS/DFS/Dijkstra).

Keyboard controls (all in `App._bind_events`; there are **no on-canvas buttons**): 1-5 select algorithm,
Space runs or toggles pause mid-replay, R full reset (resets weights to 1 *before* the repaint pass),
C clears results only (placement + terrain kept), M perfect maze, G random weights, H cycles the heuristic
(Manhattan -> Euclidean -> ...), Up/Down double/halve playback speed, and holding W + click/drag paints walls
(W+click on a WALL toggles it back to OFF). Click semantics: 1st click = START, 2nd = END (**guarded**: only
OFF cells accepted, and END may not share the START cell); after both are placed (`_placement >= 2`) plain
clicks do nothing and walls can only be painted with W held.

### Algorithms (`SearchAlgorithms/`)

Five algorithm classes: `BreadthFirstSearch` (`breadth_first_search.py`), `DepthFirstSearch`
(`depth_first_search.py`), `Dijkstra` (`dijkstra.py`), `A_Star` (`A_Star.py`), `Greedy` (`greedy.py`). Each
takes `(controller, start, end)` and mutates node states via the controller as it searches, so the user watches
FRONTIER -> CHECKED -> SHORTEST appear. All five return `None` today; the UI does not need a return value — it
infers the outcome from the recorded event log (a SHORTEST entry means a path was found) and shows it as the
panel status line.

`A_Star` and `Greedy` additionally take an optional `heuristic` constructor param defaulting to
`heuristics.manhattan.manhattan`. The UI exposes the choice: the H key cycles `ui/app.py`'s `HEURISTICS`
tuple (Manhattan, Euclidean) and `a_star()`/`greedy()` pass the selected function as `heuristic=`. `A_Star`
scores with `f = g + h` over a lazy-deletion heap
(`(f, count, node)` tuples); `Greedy` keys the heap on the pure heuristic `h(n, end)` (no distance tracking, so
it's fast but not optimal — `greedy_tests.py` asserts it can return a longer path than necessary).

`SearchAlgorithms/heuristics/` holds module-level heuristic functions, each taking `(a: Node, b: Node)`:

- `manhattan.py` — `manhattan(a, b) -> int`, `|dr| + |dc|`.
- `euclidean.py` — `euclidean(a, b) -> float`, `math.dist(...)`. Note it's a non-integer lower bound on step
  counts — fine as an A* heuristic, never for step counting.

The three heap-based algorithms (Dijkstra, A*, Greedy) share the lazy-deletion pattern: `(priority, count,
node)` tuples with a tie-break counter, stale/duplicate entries skipped after pop, and a guard so an
unreachable END prints "No path found: END is not reachable from START" instead of raising `KeyError` on
reconstruction. (DFS has the same guard; BFS simply paints no path.)

Shared logic lives in `SearchAlgorithms/helper_functions.py`:

- `is_start_or_end(node)` / `is_checked_or_wall(node)` — state predicates used by the searches.
- `visit_neighbours(controller, node, queue, came_from)` — expands the 4-neighbourhood, painting FRONTIER and
  recording `came_from[n] = node`, then appends to the caller-provided `queue` (a plain `list[Node]`; BFS pops
  from the front, DFS from the back). Only BFS and DFS use it — the heap-based algorithms expand neighbours
  inline because they need to track distances/heuristic priorities.
- `get_path_from_camefrom(came_from, shortest_path, node)` — recursive reconstruction from end back to start,
  appending into the caller-provided `shortest_path` list.
- `path(controller, shortest_path)` — reverses the list and paints SHORTEST.

`came_from` is a plain dict keyed by Node identity (Node defines no `__hash__`/`__eq__`).

### Tests (`testcases/`)

- `backend_tests.py`, `helper_functions_tests.py`, `bfs_tests.py`, `dfs_tests.py`, `a_star_tests.py`,
  `greedy_tests.py`, `heuristics_tests.py`, `recording_tests.py`, `terrain_tests.py` — unittest suites over
  the model, helpers, all five algorithms, the heuristics, `RecordingController`'s log/flag behaviour, and the
  maze/weights terrain helpers. `heuristics_tests.py` checks known values, zero-at-goal, symmetry, triangle inequality, and
  admissibility/consistency against an independent BFS ground truth. `a_star_tests.py` runs every test under
  all three heuristics (`HEURISTICS = (manhattan, euclidean, zero_heuristic)`; `zero_heuristic` returns 0, so
  A* degenerates to Dijkstra).
- `fake_controller.py` — shared `FakeController`: mirrors `GridController.update_node`'s state mutation on the
  backend (so the searches' FRONTIER/WALL/CHECKED checks work) while skipping the canvas, and
  records every update so tests can assert on the painted history; also provides assertion helpers
  (`final_state`, `cells_in_state`, `positions_touched`, `states_touched_at`). Algorithm tests build their own
  small grids (`GridBackEnd(5, 5)` etc.) — they don't depend on the app's 25x25.

## Gotchas

- Coordinate mapping is transposed from intuition: `GridFrontEnd` places cell `(i, j)` at x=`i*cell_size`,
  y=`j*cell_size`, and click handling in `ui/app.py`'s `_on_click` computes `row = event.x // cell_size`.
  "Row" is the x-axis.
- Neighbour pointer naming is misleading: the four pointers step *backwards* along their axis —
  `next_up` -> `grid[i, j-1]`, `next_down` -> `grid[i, j+1]`, `next_left` -> `grid[i-1, j]`,
  `next_right` -> `grid[i+1, j]`. The linking is a consistent 4-neighbourhood, just named oddly.
- The heap-based algorithms paint CHECKED before the stale-entry check in `dijkstra.py` and `A_Star.py`
  (harmless under the min-heap invariant, but check-first is the conventional order).
- `depth_first_search.py` has a known TODO: it "over-searches" around the END when reconstructing the path.
- `SearchAlgorithms/` and `SearchAlgorithms/heuristics/` have no `__init__.py` — they work as namespace
  packages when the project root is on the path. Don't add one unless something breaks.