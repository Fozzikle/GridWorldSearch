import unittest
import numpy as np
from grid_backend import GridBackEnd
from node import Node
from node_state import NodeState

class TestBackend(unittest.TestCase):
    rows = 20
    cols = 20
    states = [NodeState.OFF, NodeState.START, NodeState.END, NodeState.CHECKED, NodeState.FRONTIER, NodeState.WALL,
              NodeState.SHORTEST]

    def setUp(self):
        # fresh grid per test so mutations never leak between test methods
        self.backend = GridBackEnd(self.rows, self.cols)

    # First run Tests
    def test_backend_state(self):
        self.assertIsInstance(self.backend, GridBackEnd)

    def test_grid_size(self):
        self.assertEqual(len(self.backend.grid), 400)

    def test_node_state(self):
        for i in range(self.rows):
            for j in range(self.cols):
                self.assertIsInstance(self.backend.grid[i, j], Node)

    def test_default_construction(self):
        for i in range(self.rows):
            for j in range(self.cols):
                node = self.backend.grid[i, j]
                self.assertEqual(node.state, NodeState.OFF)
                self.assertEqual(node.weight, 1)
                self.assertEqual(node.position, (i, j))

    def test_neighbour_wiring(self):
        # checks if node points to the correct neighbours
        for i in range(self.rows):
            for j in range(self.cols):
                node = self.backend.grid[i, j]
                self.assertIs(node.next_up, self.backend.grid[i, j - 1] if j > 0 else None)
                self.assertIs(node.next_down, self.backend.grid[i, j + 1] if j < self.cols - 1 else None)
                self.assertIs(node.next_left, self.backend.grid[i - 1, j] if i > 0 else None)
                self.assertIs(node.next_right, self.backend.grid[i + 1, j] if i < self.rows - 1 else None)

    def test_neighbour_symmetry(self):
        # checks that every neighbour points back to the correct node
        for i in range(self.rows):
            for j in range(self.cols):
                node = self.backend.grid[i, j]
                if node.next_up is not None:
                    self.assertIs(node.next_up.next_down, node)
                if node.next_down is not None:
                    self.assertIs(node.next_down.next_up, node)
                if node.next_left is not None:
                    self.assertIs(node.next_left.next_right, node)
                if node.next_right is not None:
                    self.assertIs(node.next_right.next_left, node)

    def test_repr(self):
        # checks node's debug __repr__
        node = self.backend.grid[3, 7]
        text = repr(node)
        self.assertIn(str(NodeState.OFF), text)
        self.assertIn("(3, 7)", text)

    # Functions tests
    def test_set_state(self):
        rng = np.random.default_rng(1)
        for state in self.states:
            for i in range(100):    
                row = rng.integers(0, self.rows, 1).item()
                col = rng.integers(0, self.cols, 1).item()
                self.backend.set_state(row, col, state=state)
                self.assertEqual(self.backend.grid[row, col].state, state)

    def test_check_state(self):
        rng = np.random.default_rng(1)
        for state in self.states:
            for i in range(100):
                row = rng.integers(0, self.rows, 1).item()
                col = rng.integers(0, self.cols, 1).item()
                self.backend.grid[row, col].state = state
                self.assertEqual(self.backend.check_state(row, col), state)

    def test_get_node(self):
        rng = np.random.default_rng(1)
        for i in range(100):
            row = rng.integers(0, self.rows, 1).item()
            col = rng.integers(0, self.cols, 1).item()
            self.assertIsInstance(self.backend.get_node((row, col)), Node)
            self.assertEqual(self.backend.get_node((row, col)), self.backend.grid[row, col])

    def test_edges_and_corners(self):
        corners = [(0, 0), (0, self.cols - 1), (self.rows - 1, 0), (self.rows - 1, self.cols - 1)]
        for row, col in corners:
            self.backend.set_state(row, col, state=NodeState.WALL)
            self.assertEqual(self.backend.check_state(row, col), NodeState.WALL)
            self.assertIsInstance(self.backend.get_node((row, col)), Node)

    def test_out_of_range(self):
        # dict tuple keys: out-of-bounds lookups raise KeyError rather than wrapping like numpy
        with self.assertRaises(KeyError):
            self.backend.grid[-1, 0]
        with self.assertRaises(KeyError):
            self.backend.get_node((self.rows, 0))
        with self.assertRaises(KeyError):
            self.backend.set_state(0, self.cols, state=NodeState.WALL)




if __name__ == "__main__":
    unittest.main()