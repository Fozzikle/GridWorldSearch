import unittest
from collections import deque
from grid_backend import GridBackEnd
from node_state import NodeState
from SearchAlgorithms.breadth_first_search import BreadthFirstSearch
from testcases.fake_controller import FakeController


def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


class TestBreadthFirstSearch(unittest.TestCase):
    """Headless BFS tests: fixed grids + FakeController, no tkinter.

    Painting contract (per the app's design):
      - START and END keep their own colours and are never repainted;
      - only the intermediate cells of the found path turn SHORTEST (yellow);
      - BFS is unweighted, so the yellow chain is always a shortest path.
    """

    def setUp(self):
        self._new_grid(5, 5)

    def _new_grid(self, rows, cols):
        self.backend = GridBackEnd(rows, cols)
        self.controller = FakeController(self.backend)

    # setup helpers

    def _set(self, row, col, state):
        self.backend.grid[(row, col)].state = state

    def _run_bfs(self, start_pos, end_pos):
        self._set(*start_pos, NodeState.START)
        self._set(*end_pos, NodeState.END)
        start = self.backend.grid[start_pos]
        end = self.backend.grid[end_pos]
        BreadthFirstSearch(self.controller, start, end).bfs()

    # assertion helpers

    def _yellow_chain(self, start_pos, yellow):
        """BFS from START across yellow cells; returns the reachable ones.

        If the painted chain is a genuine path it equals the whole yellow set;
        stray or disconnected yellow cells would be left out.
        """
        found, frontier = set(), deque()
        for cell in yellow:
            if manhattan(cell, start_pos) == 1:
                found.add(cell)
                frontier.append(cell)
        while frontier:
            cell = frontier.popleft()
            for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nxt = (cell[0] + dr, cell[1] + dc)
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

        # optimality: BFS paints exactly the shortest number of intermediate cells
        self.assertEqual(len(yellow), expected_intermediates)

        # the yellow cells form one connected chain from START to END
        self.assertEqual(self._yellow_chain(start_pos, yellow), yellow)
        self.assertTrue(any(manhattan(cell, end_pos) == 1 for cell in yellow))

        # progress is visualised: every path cell went FRONTIER -> CHECKED -> SHORTEST
        for cell in yellow:
            self.assertIn(cell, self.controller.positions_touched(NodeState.FRONTIER))
            self.assertIn(cell, self.controller.positions_touched(NodeState.CHECKED))
        return yellow

    # tests

    def test_open_grid_finds_shortest_path(self):
        # (0,0) -> (3,4) is 7 moves, so exactly 6 intermediate cells should turn yellow
        self._run_bfs((0, 0), (3, 4))
        self._assert_found_path((0, 0), (3, 4), expected_intermediates=6)

    def test_path_detours_around_walls(self):
        # wall at (0,1) blocks the direct row; the detour via row 1 costs 6 moves
        self._set(0, 1, NodeState.WALL)
        self._run_bfs((0, 0), (0, 4))
        yellow = self._assert_found_path((0, 0), (0, 4), expected_intermediates=5)

        # the wall is never searched through and keeps its colour
        self.assertNotIn((0, 1), yellow)
        self.assertEqual(self.controller.final_state(0, 1), NodeState.WALL)

    def test_adjacent_start_and_end_paint_no_path(self):
        # the path is just START -> END, so no yellow cells; start and end are
        # never repainted, though normal expansion paints FRONTIER elsewhere
        self._run_bfs((0, 0), (0, 1))
        self.assertEqual(self.controller.cells_in_state(NodeState.SHORTEST), set())
        for row, col, _ in self.controller.updates:
            self.assertNotIn((row, col), ((0, 0), (0, 1)))
        self.assertEqual(self.controller.final_state(0, 0), NodeState.START)
        self.assertEqual(self.controller.final_state(0, 1), NodeState.END)

    def test_unreachable_end_paints_no_path(self):
        # on a 3x3 grid, (2,2)'s only two neighbours walled off means BFS must
        # terminate without painting any path. (Once bfs() returns a bool
        # status, this test should also assert False.)
        self._new_grid(3, 3)
        self._set(2, 1, NodeState.WALL)
        self._set(1, 2, NodeState.WALL)
        self._run_bfs((0, 0), (2, 2))

        self.assertEqual(self.controller.cells_in_state(NodeState.SHORTEST), set())
        self.assertEqual(self.controller.final_state(0, 0), NodeState.START)
        self.assertEqual(self.controller.final_state(2, 2), NodeState.END)

    def test_adjacent_end_never_loses_its_colour(self):
        # edge case: END is enqueued as a neighbour and popped as the goal, but
        # must never be painted FRONTIER/CHECKED/SHORTEST along the way
        self._run_bfs((0, 0), (2, 2))
        for state in self.controller.states_touched_at(2, 2):
            self.assertNotIn(state, (NodeState.FRONTIER, NodeState.CHECKED, NodeState.SHORTEST))
        self.assertEqual(self.controller.final_state(2, 2), NodeState.END)


if __name__ == '__main__':
    unittest.main()