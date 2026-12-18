import unittest

from grid_backend import GridBackEnd
from node_state import NodeState
from SearchAlgorithms.breadth_first_search import BreadthFirstSearch
from ui.recording import RecordingController


class StandInFrontend:
    """Headless stand-in for GridFrontEnd: records every set_state call."""

    def __init__(self):
        self.draws = []

    def set_state(self, row, col, colour, new_state, weight=1):
        self.draws.append((row, col, colour, new_state))


class TestRecordingController(unittest.TestCase):
    def setUp(self):
        self.backend = GridBackEnd(5, 5)
        self.frontend = StandInFrontend()
        self.controller = RecordingController(self.frontend, self.backend)

    def test_recording_logs_events_without_drawing(self):
        self.controller.recording = True
        events = [
            (0, 0, NodeState.START),
            (4, 4, NodeState.END),
            (2, 1, NodeState.WALL),
            (1, 0, NodeState.FRONTIER),
            (0, 1, NodeState.CHECKED),
        ]
        for row, col, state in events:
            self.controller.update_node(row, col, state)

        # every event landed in the log, in order
        self.assertEqual(self.controller.event_log, events)
        # backend node states updated
        for row, col, state in events:
            self.assertEqual(self.backend.grid[(row, col)].state, state)
        # nothing drawn on the frontend
        self.assertEqual(self.frontend.draws, [])

    def test_not_recording_draws_and_does_not_log(self):
        self.controller.recording = False
        self.controller.update_node(0, 0, NodeState.START)
        self.controller.update_node(2, 2, NodeState.WALL)

        # frontend was drawn for each update, backend state set
        self.assertEqual(len(self.frontend.draws), 2)
        self.assertEqual({d[0:2] for d in self.frontend.draws}, {(0, 0), (2, 2)})
        self.assertEqual(self.backend.grid[(0, 0)].state, NodeState.START)
        self.assertEqual(self.backend.grid[(2, 2)].state, NodeState.WALL)
        # the event log is untouched
        self.assertEqual(len(self.controller.event_log), 0)

    def test_record_search_then_replay_matches_final_states(self):
        # a short search-like run: BFS on a 5x5 grid with one wall in the way
        self.backend.grid[(0, 0)].state = NodeState.START
        self.backend.grid[(4, 4)].state = NodeState.END
        start = self.backend.grid[(0, 0)]
        end = self.backend.grid[(4, 4)]

        self.controller.clear_log()
        self.controller.recording = True
        BreadthFirstSearch(self.controller, start, end).bfs()

        self.assertTrue(self.controller.event_log)
        self.assertEqual(self.frontend.draws, [])
        states_during_run = {
            pos: self.backend.grid[pos].state for pos in self.backend.grid
        }

        # replay the log with recording off: draws each event, appends nothing
        log_snapshot = list(self.controller.event_log)
        self.controller.recording = False
        for row, col, state in log_snapshot:
            self.controller.update_node(row, col, state)

        self.assertEqual(len(self.controller.event_log), len(log_snapshot))
        self.assertEqual(len(self.frontend.draws), len(log_snapshot))
        # one draw per event, in the same cell order
        self.assertEqual(
            [(row, col) for row, col, _, _ in self.frontend.draws],
            [(row, col) for row, col, _ in log_snapshot],
        )
        # replayed backend states match the states at the end of the run
        for pos in self.backend.grid:
            self.assertEqual(self.backend.grid[pos].state, states_during_run[pos])

    def test_clear_log(self):
        self.controller.recording = True
        self.controller.update_node(1, 1, NodeState.WALL)
        self.controller.update_node(2, 2, NodeState.FRONTIER)
        self.assertEqual(len(self.controller.event_log), 2)
        self.controller.clear_log()
        self.assertEqual(self.controller.event_log, [])


if __name__ == "__main__":
    unittest.main()