# GridWorldSearch

An interactive, dark-themed pathfinding visualiser built with Python and tkinter.

## Features

- **Interactive grid** — click to place the start (S) and goal (G); hold **W** and click/drag to paint walls.
- **Five search algorithms** — BFS, DFS, Dijkstra, A*, and Greedy Best-First Search, each with a side panel
  describing its complexity, frontier strategy, and behaviour.
- **Weighted terrain** — cells can carry weights from 1 to 9 (shown in a distinct earth tone); Dijkstra, A*, and
  Greedy account for them.
- **Maze generator** — carve a perfect maze with recursive backtracking, plus a one-key random-weight generator.
- **Animated replay** — algorithm runs are recorded event-by-event and replayed on screen, with adjustable
  playback speed and pause/resume, so you can study the search at your own pace.
- **Live statistics** — nodes expanded, peak frontier size, path length, and run time, updated as the animation
  plays.
- **Selectable heuristics** — cycle between Manhattan and Euclidean for A* and Greedy with **H**.

## Algorithms

| Key | Algorithm | Time complexity | Optimal? | Notes |
|-----|-----------|-----------------|----------|-------|
| 1 | Breadth-First Search | O(V + E) | Yes (unweighted) | Expands level by level with a FIFO queue |
| 2 | Depth-First Search | O(V + E) | No | Expands deepest-first with a LIFO stack |
| 3 | Dijkstra's algorithm | O((V + E) log V) | Yes | Uniform-cost search with a lazy-deletion min-heap |
| 4 | A* Search | O((V + E) log V) | Yes | f = g + h over the selected heuristic |
| 5 | Greedy Best-First | O((V + E) log V) | No | Keys the heap on the pure heuristic h(n); fast, not optimal |

Heuristics available for A* and Greedy (cycle with **H**): **Manhattan** (|Δr| + |Δc|) and **Euclidean**
(mathematical distance).

## Requirements

- Python 3.14+ (tkinter ships with the standard Python installers)
- The application itself runs on the Python standard library alone — no third-party runtime dependencies
- [numpy](https://numpy.org) — used by the test suite

Install the pinned environment from `requirements.txt`:

```bash
pip install -r requirements.txt
```

## Getting started

Clone the repository and install dependencies from the project root:

```bash
git clone https://github.com/<your-username>/GridWorldSearch.git
cd GridWorldSearch
python -m venv .venv
.venv/Scripts/activate        # Windows (use .venv/bin/activate on Linux/macOS)
pip install -r requirements.txt
```

Run the app (imports expect the project root as the working directory):

```bash
python main.py
```

## Controls

| Input | Action |
|-------|--------|
| Click | Place start (first click), then goal (second click) |
| **W** + click / drag | Paint walls (W + click on a wall toggles it back off) |
| **1–5** | Select algorithm |
| **Space** | Run the selected algorithm / pause or resume a running animation |
| **R** | Full reset — clears walls, terrain, and results |
| **C** | Clear results only (keeps your layout and terrain) |
| **M** | Generate a perfect maze |
| **G** | Assign random terrain weights (1–9) |
| **H** | Cycle the heuristic (Manhattan → Euclidean) |
| **↑ / ↓** | Double / halve playback speed |

## Running the tests

The test suite is plain `unittest`, runs fully headless, and must be invoked from the project root:

```bash
python -m unittest discover -t . -s testcases -p "*_tests.py" -v
```

> **Note:** the `-p "*_tests.py"` pattern is required — test files use the `_tests.py` suffix, which does not
> match unittest's default `test*.py` discovery pattern.

To run a single test:

```bash
python -m unittest testcases.backend_tests.TestBackend.test_grid_size -v
```

## Project structure

```
GridWorldSearch/
├── UI.py                     # Entry point — constructs App and starts the mainloop
├── grid_backend.py           # Model: node grid keyed by (row, col) tuples
├── node.py                   # Node: state, weight, position, neighbour pointers
├── node_state.py             # NodeState enum (OFF/WALL/START/END/FRONTIER/CHECKED/SHORTEST)
├── grid_frontend.py          # View: canvas rectangles and item mapping
├── grid_connect.py           # Controller: state→colour map and node updates
├── ui/                       # Application package
│   ├── app.py                # App: layout, event handling, record-then-replay runner
│   ├── panel.py              # InfoPanel: algorithm info, live stats, legend, controls
│   ├── recording.py          # RecordingController: headless event log for replay
│   ├── terrain.py            # Maze generation and random weight assignment
│   └── algorithm_info.py     # Per-algorithm panel content
├── SearchAlgorithms/         # The five search implementations
│   ├── breadth_first_search.py
│   ├── depth_first_search.py
│   ├── dijkstra.py
│   ├── A_Star.py
│   ├── greedy.py
│   ├── helper_functions.py   # Shared neighbour expansion and path reconstruction
│   └── heuristics/           # manhattan.py, euclidean.py
└── testcases/                # unittest suites (headless, no Tk required)
```

## Architecture

The project follows an MVC-style split: the **model** (`grid_backend.py`, `node.py`) stores nodes in a dict
keyed by `(row, col)` tuples, the **view** (`grid_frontend.py`) paints canvas rectangles, and the
**controller** (`grid_connect.py`) is the single channel through which state changes reach the screen. Algorithms
never touch the canvas directly — they mutate node states through the controller, which keeps them fully
testable against a fake controller.

For animation, the app uses a **record-then-replay** approach: the algorithm runs synchronously while the
controller logs every state change, then the log is replayed on screen at a controllable speed. This keeps
rendering independent of search performance.

## License

This project is currently unlicensed. See the repository owner for intended use.