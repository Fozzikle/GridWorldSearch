import unittest
from collections import deque
from grid_backend import GridBackEnd
from node_state import NodeState
from SearchAlgorithms.greedy import Greedy
from SearchAlgorithms.heuristics.euclidean import euclidean
from SearchAlgorithms.heuristics.manhattan import manhattan
from testcases.fake_controller import FakeController


def decoy_heuristic(node, goal):
    """Manhattan distance to a decoy point at (4, 0) instead of the real goal.

    A deliberate lie — greedy search trusts the heuristic completely, so it
    follows the decoy and takes a longer way round. The path it returns is
    still a valid path (if one exists); it just isn't optimal.
    """
    row, col = node.position
    return abs(row - 4) + abs(col - 0)


class TestGreedy(unittest.TestCase):
    """Headless greedy best-first tests: fixed grids + FakeController, no tkinter.

    Painting contract is the same as the A* suite: START and END keep their
    colours, only intermediate path cells turn SHORTEST. The difference is
    optimality: A* with an admissible heuristic always paints the shortest
    path, greedy never promises that — so these tests assert the path is a
    genuine connected chain rather than an exact length, except where the
    layout leaves no choice or the test deliberately shows non-optimality.
    """

    HEURISTICS = (manhattan, euclidean)

    def setUp(self):
        self._new_grid(5, 5)

    def _new_grid(self, rows, cols):
        self.backend = GridBackEnd(rows, cols)
        self.controller = FakeController(self.backend)

    # setup helpers

    def _set(self, row, col, state):
        self.backend.grid[(row, col)].state = state

    def _run_greedy(self, start_pos, end_pos, heuristic=manhattan):
        # START/END states MUST be set before the search: path reconstruction
        # stops at a node whose state is START, so leaving START in OFF state
        # would recurse until RecursionError (same caveat as the A* suite)
        self._set(*start_pos, NodeState.START)
        self._set(*end_pos, NodeState.END)
        start = self.backend.grid[start_pos]
        end = self.backend.grid[end_pos]
        Greedy(self.controller, start, end, heuristic=heuristic).greedy()

    # assertion helpers (same contract as a_star_tests, minus the length check)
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

    def _assert_found_path(self, start_pos, end_pos):
        yellow = self.controller.cells_in_state(NodeState.SHORTEST)

        # start and end keep their own colours and are never painted at all
        self.assertEqual(self.controller.final_state(*start_pos), NodeState.START)
        self.assertEqual(self.controller.final_state(*end_pos), NodeState.END)
        for row, col, _ in self.controller.updates:
            self.assertNotIn((row, col), (start_pos, end_pos))

        # a path was found: yellow is non-empty...
        self.assertTrue(yellow)

        # ...and forms one connected chain from START to END
        self.assertEqual(self._yellow_chain(start_pos, yellow), yellow)
        end_neighbours = self._neighbours(end_pos)
        self.assertTrue(any(cell in end_neighbours for cell in yellow))

        # progress is visualised: every path cell went FRONTIER -> CHECKED
        for cell in yellow:
            self.assertIn(cell, self.controller.positions_touched(NodeState.FRONTIER))
            self.assertIn(cell, self.controller.positions_touched(NodeState.CHECKED))
        return yellow

    # tests
    def test_open_grid_finds_a_path(self):
        # greedy with an honest heuristic still reaches the goal — but the
        # length is not guaranteed optimal, so only structure is asserted
        for heuristic in self.HEURISTICS:
            with self.subTest(heuristic=heuristic.__name__):
                self._new_grid(5, 5)  # fresh grid so painted history stays per-heuristic
                self._run_greedy((0, 0), (3, 4), heuristic)
                self._assert_found_path((0, 0), (3, 4))

    def test_path_detours_around_walls(self):
        # wall at (0,1) blocks the direct row; greedy must still find a way
        for heuristic in self.HEURISTICS:
            with self.subTest(heuristic=heuristic.__name__):
                self._new_grid(5, 5)
                self._set(0, 1, NodeState.WALL)
                self._run_greedy((0, 0), (0, 4), heuristic)
                yellow = self._assert_found_path((0, 0), (0, 4))

                # the wall is never searched through and keeps its colour
                self.assertNotIn((0, 1), yellow)
                self.assertEqual(self.controller.final_state(0, 1), NodeState.WALL)

    def test_adjacent_start_and_end_paint_no_path(self):
        # the path is just START -> END, so no yellow cells; start and end are
        # never repainted (END is enqueued but its FRONTIER paint is skipped),
        # though normal expansion paints FRONTIER elsewhere — same contract
        # as the BFS suite
        self._run_greedy((0, 0), (0, 1))
        self.assertEqual(self.controller.cells_in_state(NodeState.SHORTEST), set())
        for row, col, _ in self.controller.updates:
            self.assertNotIn((row, col), ((0, 0), (0, 1)))
        self.assertEqual(self.controller.final_state(0, 0), NodeState.START)
        self.assertEqual(self.controller.final_state(0, 1), NodeState.END)

    def test_unreachable_end_paints_no_path(self):
        # on a 3x3 grid, (2,2)'s only two neighbours walled off means greedy
        # must terminate without painting any path. (Once greedy() returns a
        # bool status, this test should also assert False.)
        self._new_grid(3, 3)
        self._set(2, 1, NodeState.WALL)
        self._set(1, 2, NodeState.WALL)
        self._run_greedy((0, 0), (2, 2))

        self.assertEqual(self.controller.cells_in_state(NodeState.SHORTEST), set())
        self.assertEqual(self.controller.final_state(0, 0), NodeState.START)
        self.assertEqual(self.controller.final_state(2, 2), NodeState.END)

    def test_end_and_start_never_lose_their_colour(self):
        # edge case: END is enqueued as a neighbour and popped as the goal, but
        # must never be painted FRONTIER/CHECKED/SHORTEST; START is popped
        # first but its CHECKED paint is skipped entirely
        self._run_greedy((0, 0), (2, 2))
        for state in self.controller.states_touched_at(2, 2):
            self.assertNotIn(state, (NodeState.FRONTIER, NodeState.CHECKED, NodeState.SHORTEST))
        self.assertEqual(self.controller.states_touched_at(0, 0), [])
        self.assertEqual(self.controller.final_state(0, 0), NodeState.START)
        self.assertEqual(self.controller.final_state(2, 2), NodeState.END)

    def test_misleading_heuristic_finds_longer_path(self):
        # the defining tradeoff of greedy search: with a lying heuristic it
        # still finds *a* path, but not a short one. (0,0) -> (2,4) is 6 moves
        # (5 intermediates) optimally; chasing the decoy at (4,0) drags the
        # search down first and back, yielding a 7-intermediate path.
        self._run_greedy((0, 0), (2, 4), heuristic=decoy_heuristic)
        yellow = self._assert_found_path((0, 0), (2, 4))
        self.assertGreater(len(yellow), 5)


if __name__ == '__main__':
    unittest.main()