import unittest
from collections import deque
from grid_backend import GridBackEnd
from node_state import NodeState
from SearchAlgorithms.depth_first_search import DepthFirstSearch
from testcases.fake_controller import FakeController


def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


class TestDepthFirstSearch(unittest.TestCase):
    """Headless DFS tests: fixed grids + FakeController, no tkinter.

    Painting contract (same app-level rules as the BFS tests):
      - START and END keep their own colours and are never repainted;
      - only the intermediate cells of the found path turn SHORTEST (yellow).

    How these tests differ from bfs_tests.py, and why:
      - DFS is depth-preferring, so the yellow path can meander far past the
        shortest route (see the 'over searching' TODO in depth_first_search.py).
        These tests assert path *validity* (connected, wall-free, adjacent to
        both endpoints) but never an exact cell count.
      - 'Adjacent' does not mean instant: END is pushed as a neighbour of START
        but stays buried until the stack unwinds back to it, so even next-door
        endpoints get a long painted path.
      - An unreachable END terminates without painting a path: dfs() guards
        the came_from lookup (like dijkstra.py and greedy.py).
    """

    def setUp(self):
        self._new_grid(5, 5)

    def _new_grid(self, rows, cols):
        self.backend = GridBackEnd(rows, cols)
        self.controller = FakeController(self.backend)

    # setup helpers

    def _set(self, row, col, state):
        self.backend.grid[(row, col)].state = state

    def _run_dfs(self, start_pos, end_pos):
        self._set(*start_pos, NodeState.START)
        self._set(*end_pos, NodeState.END)
        start = self.backend.grid[start_pos]
        end = self.backend.grid[end_pos]
        DepthFirstSearch(self.controller, start, end).dfs()

    # assertion helpers

    def _yellow_chain(self, start_pos, yellow):
        """BFS from START across yellow cells; returns the reachable ones.

        If the painted set is a genuine connected path it equals the whole
        yellow set; stray or disconnected yellow cells would be left out.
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

    def _assert_found_path(self, start_pos, end_pos):
        yellow = self.controller.cells_in_state(NodeState.SHORTEST)

        # start and end keep their own colours, and are never painted
        self.assertEqual(self.controller.final_state(*start_pos), NodeState.START)
        self.assertEqual(self.controller.final_state(*end_pos), NodeState.END)
        self.assertNotIn(start_pos, yellow)
        self.assertNotIn(end_pos, yellow)
        for row, col, _ in self.controller.updates:
            self.assertNotIn((row, col), (start_pos, end_pos))

        # validity lower bound: any real path is at least manhattan-1 long.
        # (No upper bound is asserted -- DFS may legitimately meander.)
        self.assertGreaterEqual(len(yellow), manhattan(start_pos, end_pos) - 1)

        # the yellow cells form one connected chain touching both endpoints
        self.assertEqual(self._yellow_chain(start_pos, yellow), yellow)
        self.assertTrue(any(manhattan(cell, end_pos) == 1 for cell in yellow))

        # progress is visualised: every path cell went FRONTIER -> CHECKED
        # before turning SHORTEST
        for cell in yellow:
            self.assertIn(cell, self.controller.positions_touched(NodeState.FRONTIER))
            self.assertIn(cell, self.controller.positions_touched(NodeState.CHECKED))
        return yellow

    # tests

    def test_open_grid_finds_a_valid_path(self):
        # (0,0) -> (3,4) is 7 moves, but DFS may paint a much longer detour;
        # what is guaranteed is a valid connected path, not a short one
        self._run_dfs((0, 0), (3, 4))
        self._assert_found_path((0, 0), (3, 4))

    def test_path_detours_around_walls(self):
        # wall at (0,1) blocks the direct row; whatever DFS paints must avoid it
        self._set(0, 1, NodeState.WALL)
        self._run_dfs((0, 0), (0, 4))
        yellow = self._assert_found_path((0, 0), (0, 4))

        # the wall is never searched through and keeps its colour
        self.assertNotIn((0, 1), yellow)
        self.assertEqual(self.controller.final_state(0, 1), NodeState.WALL)
        self.assertNotIn((0, 1), self.controller.positions_touched(NodeState.FRONTIER))

    def test_adjacent_endpoints_still_paint_a_valid_path(self):
        # Characterisation of the 'over searching' TODO: END is pushed as a
        # neighbour of START, but the stack dives deep first, so END gets
        # (re)discovered via a meandering path and the painted route can be
        # much longer than the single adjacent step. If over-searching is ever
        # short-circuited (e.g. stopping as soon as END is discovered), revisit
        # this test.
        self._run_dfs((0, 0), (0, 1))
        yellow = self._assert_found_path((0, 0), (0, 1))
        # documents today's behaviour: the meander paints at least one cell
        # even though START and END touch
        self.assertGreater(len(yellow), 0)

    def test_end_never_loses_its_colour(self):
        # END is enqueued as a neighbour (and re-enqueued by other neighbours)
        # but must never be painted FRONTIER/CHECKED/SHORTEST
        self._run_dfs((0, 0), (2, 2))
        for state in self.controller.states_touched_at(2, 2):
            self.assertNotIn(state, (NodeState.FRONTIER, NodeState.CHECKED, NodeState.SHORTEST))
        self.assertEqual(self.controller.final_state(2, 2), NodeState.END)

    def test_unreachable_end_paints_no_path(self):
        # on a 3x3 grid, (2,2)'s only two neighbours walled off means the
        # stack empties without END ever being discovered; dfs() guards the
        # came_from lookup (like dijkstra.py and greedy.py) and terminates
        # with a "No path found" print instead of crashing. (Once dfs()
        # returns a bool status, this test should also assert False.)
        self._new_grid(3, 3)
        self._set(2, 1, NodeState.WALL)
        self._set(1, 2, NodeState.WALL)

        self._run_dfs((0, 0), (2, 2))

        self.assertEqual(self.controller.cells_in_state(NodeState.SHORTEST), set())
        self.assertEqual(self.controller.final_state(0, 0), NodeState.START)
        self.assertEqual(self.controller.final_state(2, 2), NodeState.END)


if __name__ == '__main__':
    unittest.main()