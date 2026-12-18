"""Tests for ui/terrain.py — perfect-maze generation and weight assignment.

Headless: builds its own GridBackEnd(25, 25) per test, never touches tkinter.
Property-based — no test asserts on an exact maze layout; seeds are fixed
only where a reproducible grid helps diagnose a failure.
"""

import random
import unittest
from collections import deque

from grid_backend import GridBackEnd
from node_state import NodeState
from ui.terrain import assign_weights, generate_maze


def room_cells(rows=25, cols=25):
    """All 144 room cells (odd,odd coords 1..23) on a 25x25 grid."""
    return {
        (r, c)
        for r in range(1, rows - 1, 2)
        for c in range(1, cols - 1, 2)
    }


def bfs_reachable(grid, origin):
    """All non-WALL positions reachable from origin via 4-neighbour steps."""
    seen = {origin}
    queue = deque([origin])
    while queue:
        row, col = queue.popleft()
        node = grid.grid[row, col]
        for neighbour in (node.next_up, node.next_down, node.next_left, node.next_right):
            if neighbour is None or neighbour.state == NodeState.WALL:
                continue
            pos = neighbour.position
            if pos not in seen:
                seen.add(pos)
                queue.append(pos)
    return seen


class TerrainTests(unittest.TestCase):
    def make_grid(self):
        return GridBackEnd(25, 25)

    def test_maze_wall_fraction_in_band(self):
        """A perfect maze on 25x25 has 144 rooms + 143 corridor cells open,
        i.e. exactly 338/625 = 54.08% walls; test the 50-60% band."""
        grid = self.make_grid()
        generate_maze(grid, (0, 0), (24, 24), rng=random.Random(1))
        walls = sum(1 for node in grid.grid.values() if node.state == NodeState.WALL)
        fraction = walls / len(grid.grid)
        self.assertGreaterEqual(fraction, 0.50)
        self.assertLessEqual(fraction, 0.60)

    def test_all_rooms_reachable_from_start(self):
        grid = self.make_grid()
        (start_row, start_col), _ = generate_maze(grid, (5, 5), (17, 9), rng=random.Random(2))
        reachable = bfs_reachable(grid, (start_row, start_col))
        self.assertEqual(room_cells() - reachable, set())

    def test_maze_is_perfect_exactly_one_open_path_between_rooms(self):
        """Spanning-tree property: open cells = 2 * rooms - 1, so the open
        region is a tree (perfect maze) — every room reachable, no cycles."""
        grid = self.make_grid()
        generate_maze(grid, (1, 1), (23, 23), rng=random.Random(3))
        open_count = sum(1 for node in grid.grid.values() if node.state != NodeState.WALL)
        self.assertEqual(open_count, 2 * 144 - 1)

    def test_returned_start_end_on_non_wall_with_states(self):
        grid = self.make_grid()
        (start_row, start_col), (end_row, end_col) = generate_maze(
            grid, (2, 2), (20, 24), rng=random.Random(4)
        )
        # Snapped coordinates are rooms: odd, within 1..23, distinct cells.
        self.assertEqual((start_row, start_col), (3, 3))
        self.assertEqual((end_row, end_col), (21, 23))
        self.assertNotEqual((start_row, start_col), (end_row, end_col))
        for pos, expected in (((start_row, start_col), NodeState.START),
                              ((end_row, end_col), NodeState.END)):
            node = grid.grid[pos]
            self.assertNotEqual(node.state, NodeState.WALL)
            self.assertEqual(node.state, expected)

    def test_already_on_room_positions_returned_unchanged(self):
        grid = self.make_grid()
        start, end = generate_maze(grid, (7, 11), (19, 5), rng=random.Random(5))
        self.assertEqual(start, (7, 11))
        self.assertEqual(end, (19, 5))

    def test_generate_maze_reproducible_with_seed(self):
        grid_a, grid_b = self.make_grid(), self.make_grid()
        generate_maze(grid_a, (0, 0), (24, 24), rng=random.Random(42))
        generate_maze(grid_b, (0, 0), (24, 24), rng=random.Random(42))
        states_a = [grid_a.grid[pos].state for pos in sorted(grid_a.grid)]
        states_b = [grid_b.grid[pos].state for pos in sorted(grid_b.grid)]
        self.assertEqual(states_a, states_b)

    def test_assign_weights_ranges(self):
        grid = self.make_grid()
        generate_maze(grid, (1, 1), (23, 23), rng=random.Random(6))
        assign_weights(grid, rng=random.Random(7))
        for node in grid.grid.values():
            if node.state == NodeState.WALL:
                self.assertEqual(node.weight, 1)
            else:
                self.assertGreaterEqual(node.weight, 1)
                self.assertLessEqual(node.weight, 9)

    def test_assign_weights_leaves_walls_alone_and_varies(self):
        grid = self.make_grid()
        generate_maze(grid, (1, 1), (23, 23), rng=random.Random(8))
        weights_before = {pos: node.weight for pos, node in grid.grid.items()}
        assign_weights(grid, rng=random.Random(9))
        for pos, node in grid.grid.items():
            if node.state == NodeState.WALL:
                self.assertEqual(node.weight, 1)
                self.assertEqual(weights_before[pos], 1)
        # With 287 open cells and 9 possible weights, essentially all of
        # 1..9 appear; at least two distinct values must show up.
        values = {node.weight for node in grid.grid.values() if node.state != NodeState.WALL}
        self.assertGreaterEqual(len(values), 2)

    def test_assign_weights_on_plain_grid(self):
        """No walls at all: every weight in 1..9."""
        grid = self.make_grid()
        assign_weights(grid, rng=random.Random(10))
        for node in grid.grid.values():
            self.assertGreaterEqual(node.weight, 1)
            self.assertLessEqual(node.weight, 9)


if __name__ == "__main__":
    unittest.main()