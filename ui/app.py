"""Application shell for the GridWorldSearch dark UI.

App owns the tk.Tk root, the 25x25 grid canvas, and the InfoPanel. It wires
GridFrontEnd + GridBackEnd + RecordingController together, drives the five
search algorithms through a record-then-replay animation (record synchronously
and time it, restore the grid, then play the event log back via root.after()),
and handles all keyboard/mouse interaction.

Importing this module is safe headless: tkinter is imported but no tk.Tk() is
created until App() is constructed.
"""

import time
import tkinter as tk
from grid_backend import GridBackEnd
from grid_frontend import GridFrontEnd
from node_state import NodeState
from ui.algorithm_info import ALGORITHMS
from ui.panel import InfoPanel, PANEL_MAX, WIDTH
from ui.recording import RecordingController
from ui.terrain import assign_weights, generate_maze
from SearchAlgorithms.A_Star import A_Star
from SearchAlgorithms.breadth_first_search import BreadthFirstSearch
from SearchAlgorithms.depth_first_search import DepthFirstSearch
from SearchAlgorithms.dijkstra import Dijkstra
from SearchAlgorithms.greedy import Greedy
from SearchAlgorithms.heuristics.euclidean import euclidean
from SearchAlgorithms.heuristics.manhattan import manhattan

ROWS = COLS = 25
CELL_SIZE = 20
CANVAS_BG = "#0d1117"

BASE_WIDTH = 900  # baseline window width; the panel only grows beyond this

SPEED_MIN, SPEED_MAX, SPEED_DEFAULT = 1, 400, 30
REPLAY_TICK_S = 0.03  # replay polls ~33x/s and draws speed*TICK steps per tick

# (name, callable) pairs for the heuristic cycle; H steps through them.
HEURISTICS = (
    ("Manhattan", manhattan),
    ("Euclidean", euclidean),
)


class App:
    """Owns the window, the grid stack, and every user interaction."""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Grid World Search")
        self.root.geometry(f"{BASE_WIDTH}x780")

        # grid stack
        self.backend = GridBackEnd(ROWS, COLS)
        self.canvas = tk.Canvas(
            self.root, width=ROWS * CELL_SIZE, height=COLS * CELL_SIZE,
            bg=CANVAS_BG, highlightthickness=0,
        )
        self.canvas.pack(side="left", fill="both", expand=True, padx=(10, 0), pady=10)
        self.frontend = GridFrontEnd(self.canvas, ROWS, COLS, CELL_SIZE)
        # The canvas stretches to fill any leftover window space; the frontend
        # rescales its cells (square, centred) to the new dimensions.
        self.canvas.bind(
            "<Configure>",
            lambda e: self.frontend.resize(e.width, e.height),
        )
        self.controller = RecordingController(self.frontend, self.backend)

        self.panel = InfoPanel(self.root)
        self.panel.pack(side="right", fill="y", padx=(0, 10), pady=10)

        # interaction state
        self._algorithm_key = 1
        self._heuristic_index = 0
        self._placement = 0  # 0 = awaiting START, 1 = awaiting END, 2 = both placed
        self._start = None
        self._end = None
        self._w_held = False
        self._last_painted = None  # last cell touched while dragging walls

        # replay state
        self._speed = SPEED_DEFAULT
        self._replaying = False
        self._paused = False
        self._replay_after = None
        self._replay_index = 0
        self._replay_carry = 0.0
        self._frontier: set = set()
        self._found = False
        self._stats = self._zeroed_stats()

        self._bind_events()
        self.panel.set_heuristic(HEURISTICS[self._heuristic_index][0])

    # algorithm wrappers (called via _dispatch)

    def bfs(self):
        BreadthFirstSearch(self.controller, self._start_node(), self._end_node()).bfs()

    def dfs(self):
        DepthFirstSearch(self.controller, self._start_node(), self._end_node()).dfs()

    def djk(self):
        Dijkstra(self.controller, self._start_node(), self._end_node()).dijkstra()

    def a_star(self):
        A_Star(
            self.controller, self._start_node(), self._end_node(),
            heuristic=self._heuristic_fn,
        ).a_star()

    def greedy(self):
        Greedy(
            self.controller, self._start_node(), self._end_node(),
            heuristic=self._heuristic_fn,
        ).greedy()

    def _start_node(self):
        return self.backend.get_node(self._start)

    def _end_node(self):
        return self.backend.get_node(self._end)

    @property
    def _heuristic_fn(self):
        return HEURISTICS[self._heuristic_index][1]

    def _dispatch(self):
        {1: self.bfs, 2: self.dfs, 3: self.djk, 4: self.a_star,
         5: self.greedy}[self._algorithm_key]()

    # event wiring

    def _bind_events(self):
        root = self.root
        for digit in range(1, 6):
            root.bind(
                f"<Key-{digit}>",
                lambda _e, k=digit: self._select_algorithm(k),
            )
        for letter, handler in (
            ("r", self._on_reset),
            ("c", self._on_clear),
            ("m", self._on_maze),
            ("g", self._on_weights),
            ("h", self._on_heuristic),
        ):
            # bind both cases: Shift produces the uppercase keysym
            root.bind(f"<Key-{letter}>", lambda _e, h=handler: h())
            root.bind(f"<Key-{letter.upper()}>", lambda _e, h=handler: h())
        root.bind("<Key-space>", self._on_space)
        root.bind("<Up>", self._on_faster)
        root.bind("<Down>", self._on_slower)
        for w in ("w", "W"):
            root.bind(f"<Key-{w}>", self._on_w_down)
            root.bind(f"<KeyRelease-{w}>", self._on_w_up)
        self.canvas.bind("<Button-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        root.bind("<Configure>", self._on_resize)

    # keyboard handlers

    def _select_algorithm(self, key):
        if key not in ALGORITHMS:
            return
        self._algorithm_key = key
        self.panel.set_algorithm(key)

    def _on_space(self, _event=None):
        if self._replaying:
            self._toggle_pause()
        else:
            self._run()

    def _on_reset(self):
        self._stop_replay()
        self.controller.clear_log()
        # weights must be reset BEFORE the repaint pass so reset_grid does not
        # paint terrain colours for cells that are about to become plain OFF
        for node in self.backend.grid.values():
            node.weight = 1
        self.controller.reset_grid(ROWS, COLS, NodeState.OFF)
        self._placement = 0
        self._start = None
        self._end = None
        self._reset_stats()
        self.panel.set_status("Ready")

    def _on_clear(self):
        self._stop_replay()
        self.controller.clear_log()
        self._clear_results()
        self._reset_stats()
        self.panel.set_status("Ready")

    def _on_maze(self):
        self._stop_replay()
        start = self._start if self._start is not None else (1, 1)
        end = self._end if self._end is not None else (ROWS - 2, COLS - 2)
        new_start, new_end = generate_maze(self.backend, start, end)
        self._start, self._end = new_start, new_end
        self._placement = 2  # both placements are taken by the maze
        self.controller.clear_log()
        # terrain.py only mutates the backend — repaint every cell from its
        # new state (this also applies terrain colours and S/G lettering)
        for (row, col), node in self.backend.grid.items():
            self.controller.update_node(row, col, node.state)
        self._reset_stats()
        self.panel.set_status("Ready")

    def _on_weights(self):
        assign_weights(self.backend)
        for (row, col), node in self.backend.grid.items():
            if node.state == NodeState.WALL:
                continue
            if (row, col) == self._start:
                self.controller.update_node(row, col, NodeState.START)
            elif (row, col) == self._end:
                self.controller.update_node(row, col, NodeState.END)
            else:
                # repaint as OFF so weight-aware terrain colour shows
                self.controller.update_node(row, col, NodeState.OFF)

    def _on_heuristic(self):
        self._heuristic_index = (self._heuristic_index + 1) % len(HEURISTICS)
        self.panel.set_heuristic(HEURISTICS[self._heuristic_index][0])

    def _on_faster(self, _event=None):
        self._speed = min(SPEED_MAX, self._speed * 2)
        self._push_stats()

    def _on_slower(self, _event=None):
        self._speed = max(SPEED_MIN, self._speed // 2)
        self._push_stats()

    def _on_w_down(self, _event=None):
        self._w_held = True

    def _on_w_up(self, _event=None):
        self._w_held = False

    def _on_resize(self, event):
        # Grow the info panel with the window (up to PANEL_MAX), taking a
        # quarter of the width beyond the baseline; the canvas keeps the rest.
        # Panel-driven resizes don't re-fire root's <Configure>, so this
        # can't feed back into itself.
        extra = max(0, event.width - BASE_WIDTH)
        self.panel.set_width(min(PANEL_MAX, WIDTH + extra // 4))

    # mouse

    def _on_press(self, event):
        cell = self.frontend.cell_at(event.x, event.y)
        if cell is None:
            return
        row, col = cell
        state = self.backend.check_state(row, col)
        self._last_painted = (row, col)

        if self._w_held:
            # wall painting never touches the placement counter; a press
            # toggles WALL <-> OFF (erasing works with a deliberate click)
            if state == NodeState.WALL:
                self.controller.update_node(row, col, NodeState.OFF)
            elif state == NodeState.OFF:
                self.controller.update_node(row, col, NodeState.WALL)
            return

        if self._placement >= 2:
            return  # both placed: plain clicks do nothing
        if state != NodeState.OFF:
            return  # only OFF cells accept placements
        if self._placement == 0:
            self._start = (row, col)
            self.controller.update_node(row, col, NodeState.START)
            self._placement = 1
        else:
            if (row, col) == self._start:
                return  # END must not share the START cell
            self._end = (row, col)
            self.controller.update_node(row, col, NodeState.END)
            self._placement = 2

    def _on_drag(self, event):
        # While W is held, dragging only ever PAINTS walls — it never toggles
        # a cell back to OFF (that stays a deliberate single W+click on the
        # press). This is what keeps click-and-drag wall painting consistent:
        # sweeping the pointer back and forth across a cell can no longer
        # alternate WALL -> OFF -> WALL and leave cells half-erased.
        if not self._w_held:
            return
        cell = self.frontend.cell_at(event.x, event.y)
        if cell is None:
            return
        row, col = cell
        if (row, col) == self._last_painted:
            return  # still inside the same cell: nothing to repaint
        self._last_painted = (row, col)
        if self.backend.check_state(row, col) == NodeState.OFF:
            self.controller.update_node(row, col, NodeState.WALL)

    # run: record, restore, replay

    def _run(self):
        if self._start is None or self._end is None:
            self.panel.set_status("Place START and END first")
            return

        self._stop_replay()
        self.controller.clear_log()
        self._clear_results()  # step 1: previous results gone, terrain kept

        open_cells = sum(
            1 for node in self.backend.grid.values()
            if node.state != NodeState.WALL
        )
        # step 2: save every node state
        saved = {
            pos: node.state for pos, node in self.backend.grid.items()
        }

        # step 3: record synchronously, timed
        started = time.perf_counter()
        self.controller.recording = True
        try:
            self._dispatch()
        except Exception:
            pass  # UI survives a failed run; the partial log still replays
        finally:
            # step 4: recording off even on exception
            elapsed = time.perf_counter() - started
            self.controller.recording = False
            # step 5: restore states (the canvas was untouched during the
            # recording run, so only log-touched cells need repainting)
            for pos in {entry[0:2] for entry in self.controller.event_log}:
                self.controller.update_node(pos[0], pos[1], saved[pos])

        # step 6: replay the event log at the current playback speed
        self._stats = {
            "expanded": 0,
            "frontier_max": 0,
            "path_length": 0,
            "time_s": elapsed,
            "open_cells": open_cells,
            "speed": self._speed,
        }
        self._frontier = set()
        self._replay_carry = 0.0
        self._replay_index = 0
        self._found = any(
            entry[2] == NodeState.SHORTEST
            for entry in self.controller.event_log
        )
        self._replaying = True
        self._paused = False
        self.panel.set_status("Running")
        self._push_stats()
        self._schedule_replay()

    def _schedule_replay(self):
        self._replay_after = self.root.after(
            int(REPLAY_TICK_S * 1000), self._replay_step
        )

    def _replay_step(self):
        self._replay_after = None
        if not self._replaying or self._paused:
            return
        log = self.controller.event_log
        self._replay_carry += self._speed * REPLAY_TICK_S
        steps = int(self._replay_carry)
        self._replay_carry -= steps
        end = min(len(log), self._replay_index + steps)
        while self._replay_index < end:
            row, col, state = log[self._replay_index]
            self._replay_index += 1
            self.controller.update_node(row, col, state)  # draws, no re-record
            self._track_event(state, (row, col))
        self._push_stats()
        if self._replay_index >= len(log):
            self._replaying = False
            self.panel.set_status("Path found" if self._found else "No path")
        else:
            self._schedule_replay()

    def _track_event(self, state, pos):
        if state == NodeState.CHECKED:
            self._stats["expanded"] += 1
        elif state == NodeState.FRONTIER:
            self._frontier.add(pos)
            if len(self._frontier) > self._stats["frontier_max"]:
                self._stats["frontier_max"] = len(self._frontier)
        elif state == NodeState.SHORTEST:
            self._stats["path_length"] += 1

    def _toggle_pause(self):
        if self._paused:
            self._paused = False
            self.panel.set_status("Running")
            self._schedule_replay()
        else:
            self._paused = True
            if self._replay_after is not None:
                self.root.after_cancel(self._replay_after)
                self._replay_after = None
            self.panel.set_status("Paused")

    def _stop_replay(self):
        if self._replay_after is not None:
            self.root.after_cancel(self._replay_after)
            self._replay_after = None
        self._replaying = False
        self._paused = False

    # results / stats helpers

    def _clear_results(self):
        """FRONTIER/CHECKED/SHORTEST cells go away; terrain/weights/S/G stay.

        Placement-driven, not state-driven: path() paints END as SHORTEST but
        leaves START alone, so after a run the backend's END cell reads
        SHORTEST while START does not — the app's own placements decide which
        state each cleared cell should return to.
        """
        for (row, col), node in self.backend.grid.items():
            if node.state not in (
                NodeState.FRONTIER, NodeState.CHECKED, NodeState.SHORTEST
            ):
                continue
            if (row, col) == self._start:
                self.controller.update_node(row, col, NodeState.START)
            elif (row, col) == self._end:
                self.controller.update_node(row, col, NodeState.END)
            else:
                self.controller.update_node(row, col, NodeState.OFF)

    @staticmethod
    def _zeroed_stats():
        return {
            "expanded": 0,
            "frontier_max": 0,
            "path_length": 0,
            "time_s": 0.0,
            "open_cells": 0,
            "speed": SPEED_DEFAULT,
        }

    def _reset_stats(self):
        self._stats = self._zeroed_stats()
        self._stats["speed"] = self._speed
        self._frontier = set()
        self._push_stats()

    def _push_stats(self):
        stats = dict(self._stats)
        stats["speed"] = self._speed
        self.panel.set_stats(stats)