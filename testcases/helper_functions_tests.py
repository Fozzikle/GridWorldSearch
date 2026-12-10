import unittest
from SearchAlgorithms import helper_functions
from grid_backend import GridBackEnd
from node import Node
from node_state import NodeState


class RecordingController:
    """Stand-in for GridController: records update_node calls instead of painting a canvas."""

    def __init__(self):
        self.updates = []

    def update_node(self, row, col, new_state):
        self.updates.append((row, col, new_state))


class TestHelperFunctions(unittest.TestCase):
    # Creating nodes of all the different states refer to NodeState class
    nodeStart = Node(state=NodeState.START, row=None, col=None)
    nodeEnd = Node(state=NodeState.END, row=None, col=None)
    nodeWALL = Node(state=NodeState.WALL, row=None, col=None)
    nodeFrontier = Node(state=NodeState.FRONTIER, row=None, col=None)
    nodeChecked = Node(state=NodeState.CHECKED, row=None, col=None)
    nodeSHORTEST = Node(state=NodeState.SHORTEST, row=None, col=None)
    nodeOFF = Node(state=NodeState.OFF, row=None, col=None)

    def setUp(self):
        # fresh grid and fake controller per test so nothing leaks between test methods
        self.backend = GridBackEnd(3, 3)
        self.controller = RecordingController()

    def test_is_start_or_end(self):
        # Testing different forms of incorrectly parsing args
        # an object without .state (42) must raise AttributeError from inside the function
        self.assertRaises(AttributeError, lambda: helper_functions.is_start_or_end(42))
        self.assertRaises(TypeError, lambda: helper_functions.is_start_or_end())
        self.assertRaises(NameError, lambda: helper_functions.is_start_or_end(node))

        # Testing correct returns based on different states
        self.assertEqual(helper_functions.is_start_or_end(self.nodeStart), True)
        self.assertEqual(helper_functions.is_start_or_end(self.nodeEnd), True)
        self.assertEqual(helper_functions.is_start_or_end(self.nodeWALL), False)
        self.assertEqual(helper_functions.is_start_or_end(self.nodeFrontier), False)
        self.assertEqual(helper_functions.is_start_or_end(self.nodeChecked), False)
        self.assertEqual(helper_functions.is_start_or_end(self.nodeSHORTEST), False)
        self.assertEqual(helper_functions.is_start_or_end(self.nodeOFF), False)

    def test_is_checked_or_wall(self):
        # Testing different forms of incorrectly parsing args
        # (the TypeError/NameError lines used to call is_start_or_end: copy-paste bug)
        self.assertRaises(AttributeError, lambda: helper_functions.is_checked_or_wall(42))
        self.assertRaises(TypeError, lambda: helper_functions.is_checked_or_wall())
        self.assertRaises(NameError, lambda: helper_functions.is_checked_or_wall(node))

        # Testing correct returns based on different states
        self.assertEqual(helper_functions.is_checked_or_wall(self.nodeStart), False)
        self.assertEqual(helper_functions.is_checked_or_wall(self.nodeEnd), False)
        self.assertEqual(helper_functions.is_checked_or_wall(self.nodeWALL), True)
        self.assertEqual(helper_functions.is_checked_or_wall(self.nodeFrontier), False)
        self.assertEqual(helper_functions.is_checked_or_wall(self.nodeChecked), True)
        self.assertEqual(helper_functions.is_checked_or_wall(self.nodeSHORTEST), False)
        self.assertEqual(helper_functions.is_checked_or_wall(self.nodeOFF), False)

    def test_visit_neighbours(self):
        start = self.backend.grid[1, 1]

        # every OFF neighbour is enqueued, recorded in came_from and painted FRONTIER
        queue, came_from = [], {}
        helper_functions.visit_neighbours(self.controller, start, queue, came_from)
        expected = {self.backend.grid[1, 0], self.backend.grid[1, 2],
                    self.backend.grid[0, 1], self.backend.grid[2, 1]}
        self.assertEqual(set(queue), expected)
        self.assertEqual(came_from, dict.fromkeys(expected, start))
        self.assertEqual(set(self.controller.updates),
                         {(row, col, NodeState.FRONTIER) for row, col in [(1, 0), (1, 2), (0, 1), (2, 1)]})

        # WALL / CHECKED / FRONTIER neighbours are skipped entirely
        self.backend.grid[1, 0].state = NodeState.WALL
        self.backend.grid[1, 2].state = NodeState.CHECKED
        self.backend.grid[0, 1].state = NodeState.FRONTIER
        self.backend.grid[2, 1].state = NodeState.CHECKED
        queue, came_from, self.controller.updates = [], {}, []
        helper_functions.visit_neighbours(self.controller, start, queue, came_from)
        self.assertEqual(queue, [])
        self.assertEqual(came_from, {})
        self.assertEqual(self.controller.updates, [])

        # START / END neighbours are recorded and enqueued, but never painted FRONTIER
        self.backend.grid[1, 0].state = NodeState.END
        self.backend.grid[0, 1].state = NodeState.START
        queue, came_from, self.controller.updates = [], {}, []
        helper_functions.visit_neighbours(self.controller, start, queue, came_from)
        self.assertEqual(set(queue), {self.backend.grid[1, 0], self.backend.grid[0, 1]})
        self.assertEqual(came_from, {self.backend.grid[1, 0]: start, self.backend.grid[0, 1]: start})
        self.assertEqual(self.controller.updates, [])

        # corner node: the None neighbour slots are skipped, only two cells are reachable
        self.backend.grid[1, 0].state = NodeState.OFF
        self.backend.grid[0, 1].state = NodeState.OFF
        queue, came_from, self.controller.updates = [], {}, []
        helper_functions.visit_neighbours(self.controller, self.backend.grid[0, 0], queue, came_from)
        self.assertEqual(set(queue), {self.backend.grid[1, 0], self.backend.grid[0, 1]})
        self.assertEqual(len(self.controller.updates), 2)

    def test_get_path_from_camefrom(self):
        start = self.backend.grid[0, 0]
        mid = self.backend.grid[0, 1]
        end = self.backend.grid[0, 2]
        start.state = NodeState.START
        came_from = {end: mid, mid: start, start: start}

        shortest_path = []
        result = helper_functions.get_path_from_camefrom(came_from, shortest_path, node=end)

        # built end -> start (the recursion order) and it is the same list, appended to in place
        self.assertIs(result, shortest_path)
        self.assertEqual(result, [end, mid, start])

        # calling with START itself terminates immediately
        self.assertEqual(helper_functions.get_path_from_camefrom(came_from, [], node=start), [start])

    def test_path(self):
        start = self.backend.grid[0, 0]
        mid = self.backend.grid[0, 1]
        end = self.backend.grid[0, 2]
        start.state = NodeState.START

        shortest_path = [end, mid, start]  # end -> start order, as get_path_from_camefrom returns it
        helper_functions.path(self.controller, shortest_path)

        # the list is reversed in place: start -> end
        self.assertEqual(shortest_path, [start, mid, end])

        # every node except START is painted SHORTEST
        self.assertEqual(self.controller.updates,
                         [(0, 1, NodeState.SHORTEST), (0, 2, NodeState.SHORTEST)])

        # a path of just START paints nothing
        self.controller.updates = []
        helper_functions.path(self.controller, [start])
        self.assertEqual(self.controller.updates, [])

if __name__ == '__main__':
    unittest.main()