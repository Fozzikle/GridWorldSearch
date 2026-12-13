import math
import unittest
from collections import deque

from grid_backend import GridBackEnd
from node import Node
from SearchAlgorithms.heuristics.euclidean import euclidean
from SearchAlgorithms.heuristics.manhattan import manhattan


def _make_grid(rows, cols):
    backend = GridBackEnd(rows, cols)
    return backend, [(r, c) for r in range(rows) for c in range(cols)]


def _neighbours(node):
    """The 4-neighbourhood via the node's own pointers, None-safe."""
    return [n for n in (node.next_up, node.next_down, node.next_left, node.next_right)
            if n is not None]


def bfs_distances(backend, target_pos):
    """Independent BFS over the grid from target_pos; returns {pos: distance}.

    Deliberately walks the graph itself instead of trusting the heuristics —
    it is the ground truth the admissibility checks compare against.
    """
    target = backend.grid[target_pos]
    dist = {target_pos: 0}
    frontier = deque([target_pos])
    while frontier:
        pos = frontier.popleft()
        for nxt in _neighbours(backend.grid[pos]):
            if nxt.position not in dist:
                dist[nxt.position] = dist[pos] + 1
                frontier.append(nxt.position)
    return dist


class TestHeuristics(unittest.TestCase):
    """Correctness checks for the heuristics used by A*.

    Two properties matter for admissible search:
    - admissibility: h(node, target) never exceeds the true shortest step
      cost, checked here against an independently computed BFS;
    - consistency: stepping one cell closer can lower h by at most 1.
    """

    def setUp(self):
        self.backend, self.positions = _make_grid(6, 6)

    def _node(self, pos):
        return self.backend.grid[pos]

    # known values

    def test_manhattan_known_values(self):
        self.assertEqual(manhattan(self._node((1, 1)), self._node((4, 3))), 5)
        self.assertEqual(manhattan(self._node((0, 0)), self._node((0, 5))), 5)
        self.assertEqual(manhattan(self._node((2, 2)), self._node((5, 5))), 6)

    def test_euclidean_known_values(self):
        # 3-4-5 triangle: straight-line distance, not step count
        self.assertAlmostEqual(euclidean(self._node((0, 0)), self._node((3, 4))), 5.0)
        self.assertAlmostEqual(euclidean(self._node((1, 1)), self._node((4, 5))), 5.0)

    def test_manhattan_is_integer_step_count(self):
        # manhattan counts steps, so it must be an int — usable as a step count
        for a, b in (((0, 0), (2, 3)), ((5, 5), (0, 0))):
            self.assertIsInstance(manhattan(self._node(a), self._node(b)), int)

    def test_euclidean_is_straight_line_lower_bound(self):
        # euclidean is never used as a step count: it's a float and can be
        # fractional even when nodes sit on integer coordinates
        self.assertIsInstance(euclidean(self._node((0, 0)), self._node((1, 2))), float)
        self.assertAlmostEqual(euclidean(self._node((0, 0)), self._node((1, 2))),
                               math.sqrt(5))

    def test_zero_at_goal(self):
        for pos in self.positions:
            self.assertEqual(manhattan(self._node(pos), self._node(pos)), 0)
            self.assertEqual(euclidean(self._node(pos), self._node(pos)), 0)

    def test_symmetry(self):
        for a in self.positions:
            for b in (self.positions[0], self.positions[-1], (3, 3)):
                self.assertEqual(manhattan(self._node(a), self._node(b)),
                                 manhattan(self._node(b), self._node(a)))
                self.assertAlmostEqual(euclidean(self._node(a), self._node(b)),
                                       euclidean(self._node(b), self._node(a)))

    def test_triangle_inequality_on_a_line(self):
        # h(a, c) <= h(a, b) + h(b, c) for collinear points
        a, b, c = (0, 0), (0, 2), (0, 5)
        self.assertLessEqual(manhattan(self._node(a), self._node(c)),
                             manhattan(self._node(a), self._node(b))
                             + manhattan(self._node(b), self._node(c)))

    # admissibility and consistency against ground-truth BFS

    def test_admissible_against_bfs(self):
        # h never overestimates the true step cost, for every node/target pair
        dist = bfs_distances(self.backend, (5, 5))
        for h in (manhattan, euclidean):
            for pos in self.positions:
                with self.subTest(heuristic=h.__name__, node=pos):
                    self.assertLessEqual(h(self._node(pos), self._node((5, 5))),
                                         dist[pos])

    def test_consistent_on_neighbours(self):
        # stepping one cell changes h by at most 1 (no cliff edges that would
        # let A* reopen nodes needlessly)
        for target in ((0, 0), (5, 5)):
            for h in (manhattan, euclidean):
                for pos in self.positions:
                    for nxt in _neighbours(self._node(pos)):
                        with self.subTest(heuristic=h.__name__, node=pos, neighbour=nxt.position):
                            self.assertLessEqual(h(self._node(pos), self._node(target)),
                                                 1 + h(nxt, self._node(target)))


if __name__ == '__main__':
    unittest.main()