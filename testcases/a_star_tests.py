import unittest
from collections import deque
from grid_backend import GridBackEnd
from node_state import NodeState
from SearchAlgorithms.A_Star import A_Star
from SearchAlgorithms.heuristics.euclidean import euclidean
from SearchAlgorithms.heuristics.manhattan import manhattan
from testcases.fake_controller import FakeController


def zero_heuristic(a, b):
    """Always 0: admissible and consistent, degenerates A* into Dijkstra.

    Stands in for "any other heuristic" — the search must find the same
    optimal path whatever admissible guide it is given.
    """
    return 0


class TestAStar(unittest.TestCase):
    """Headless A* tests: fixed grids + FakeController, no tkinter.

    Painting contract is the same as the BFS suite: START and END keep their
    colours, only intermediate path cells turn SHORTEST. Every test runs
    under every heuristic in HEURISTICS: A* with any admissible heuristic
    must find the same shortest path.
    """

    HEURISTICS = (manhattan, euclidean, zero_heuristic)

    def setUp(self):
        self._new_grid(5, 5)

    def _new_grid(self, rows, cols):
        self.backend = GridBackEnd(rows, cols)
        self.controller = FakeController(self.backend)

    # setup helpers

    def _set(self, row, col, state):
        self.backend.grid[(row, col)].state = state

    def _run_a_star(self, start_pos, end_pos, heuristic):
        # START/END states MUST be set before the search: path reconstruction
        # stops at a node whose state is START, so leaving START in OFF state
        # would recurse until RecursionError (get_path_from_camefrom would
        # never terminate because came_from[start] = start).
        self._set(*start_pos, NodeState.START)
        self._set(*end_pos, NodeState.END)
        start = self.backend.grid[start_pos]
        end = self.backend.grid[end_pos]
        A_Star(self.controller, start, end, heuristic=heuristic).a_star()

    # assertion helpers (same contract as bfs_tests)

    @staticmethod
    def _neighbours(pos):
        row, col = pos
        return {(row + 1, col), (row - 1, col), (row, col + 1), (row, col - 1)}

    def _yellow_chain(self, start_pos, yellow):
        """BFS from START across yellow cells; returns the reachable ones.

        If the painted chain is a genuine path it equals the whole yellow set;
        stray or disconnected yellow cells would be left out.
        """
        found, frontier = set(), deque()
        for cell in yellow:
            if cell in self._neighbours(start_pos):
                found.add(cell)
                frontier.append(cell)
        while frontier:
            cell = frontier.popleft()
            for nxt in self._neighbours(cell):
                if nxt in yellow and nxt not in found:
                    found.add(nxt)
                    frontier.append(nxt)
        return found

    def _assert_found_path(self, start_pos, end_pos, expected_intermediates):
        yellow = self.controller.cells_in_state(NodeState.SHORTEST)

        # start and end keep their own colours
        self.assertEqual(self.controller.final_state(*start_pos), NodeState.START)
        self.assertEqual(self.controller.final_state(*end_pos), NodeState.END)
        self.assertNotIn(start_pos, yellow)
        self.assertNotIn(end_pos, yellow)
        for row, col, _ in self.controller.updates:
            self.assertNotIn((row, col), (start_pos, end_pos))

        # optimality: A* with an admissible heuristic paints the shortest
        # number of intermediate cells, same as BFS/Dijkstra would
        self.assertEqual(len(yellow), expected_intermediates)

        # the yellow cells form one connected chain from START to END
        self.assertEqual(self._yellow_chain(start_pos, yellow), yellow)
        end_neighbours = self._neighbours(end_pos)
        self.assertTrue(any(cell in end_neighbours for cell in yellow))

        # progress is visualised: every path cell went FRONTIER -> CHECKED -> SHORTEST
        for cell in yellow:
            self.assertIn(cell, self.controller.positions_touched(NodeState.FRONTIER))
            self.assertIn(cell, self.controller.positions_touched(NodeState.CHECKED))
        return yellow

    # tests — each runs under every heuristic in HEURISTICS

    def test_open_grid_finds_shortest_path(self):
        # (0,0) -> (3,4) is 7 moves, so exactly 6 intermediate cells turn yellow
        for heuristic in self.HEURISTICS:
            with self.subTest(heuristic=heuristic.__name__):
                self._new_grid(5, 5)  # fresh grid so painted history stays per-heuristic
                self._run_a_star((0, 0), (3, 4), heuristic)
                self._assert_found_path((0, 0), (3, 4), expected_intermediates=6)

    def test_path_detours_around_walls(self):
        # wall at (0,1) blocks the direct row; the detour via row 1 costs 6 moves
        for heuristic in self.HEURISTICS:
            with self.subTest(heuristic=heuristic.__name__):
                self._new_grid(5, 5)
                self._set(0, 1, NodeState.WALL)
                self._run_a_star((0, 0), (0, 4), heuristic)
                yellow = self._assert_found_path((0, 0), (0, 4), expected_intermediates=5)

                # the wall is never searched through and keeps its colour
                self.assertNotIn((0, 1), yellow)
                self.assertEqual(self.controller.final_state(0, 1), NodeState.WALL)

    def test_adjacent_start_and_end_paint_no_path(self):
        # the path is just START -> END, so no yellow cells; END must not even
        # be painted FRONTIER when enqueued
        for heuristic in self.HEURISTICS:
            with self.subTest(heuristic=heuristic.__name__):
                self._new_grid(5, 5)
                self._run_a_star((0, 0), (0, 1), heuristic)
                self.assertEqual(self.controller.cells_in_state(NodeState.SHORTEST), set())
                for row, col, _ in self.controller.updates:
                    self.assertNotIn((row, col), ((0, 0), (0, 1)))
                self.assertEqual(self.controller.final_state(0, 0), NodeState.START)
                self.assertEqual(self.controller.final_state(0, 1), NodeState.END)

    def test_unreachable_end_paints_no_path(self):
        # on a 3x3 grid, (2,2)'s only two neighbours walled off means A* must
        # terminate without painting any path. (Once a_star() returns a bool
        # status, this test should also assert False.)
        for heuristic in self.HEURISTICS:
            with self.subTest(heuristic=heuristic.__name__):
                self._new_grid(3, 3)
                self._set(2, 1, NodeState.WALL)
                self._set(1, 2, NodeState.WALL)
                self._run_a_star((0, 0), (2, 2), heuristic)

                self.assertEqual(self.controller.cells_in_state(NodeState.SHORTEST), set())
                self.assertEqual(self.controller.final_state(0, 0), NodeState.START)
                self.assertEqual(self.controller.final_state(2, 2), NodeState.END)

    def test_end_and_start_never_lose_their_colour(self):
        # edge case: END is enqueued as a neighbour and popped as the goal, but
        # must never be painted FRONTIER/CHECKED/SHORTEST; START is popped
        # first but its CHECKED paint is skipped entirely
        for heuristic in self.HEURISTICS:
            with self.subTest(heuristic=heuristic.__name__):
                self._new_grid(5, 5)
                self._run_a_star((0, 0), (2, 2), heuristic)
                for state in self.controller.states_touched_at(2, 2):
                    self.assertNotIn(state, (NodeState.FRONTIER, NodeState.CHECKED, NodeState.SHORTEST))
                self.assertEqual(self.controller.states_touched_at(0, 0), [])
                self.assertEqual(self.controller.final_state(0, 0), NodeState.START)
                self.assertEqual(self.controller.final_state(2, 2), NodeState.END)


if __name__ == '__main__':
    unittest.main()