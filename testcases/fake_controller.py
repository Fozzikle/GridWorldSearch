"""Shared fake controller for the algorithm tests.

Unlike the recording-only stand-in used in helper_functions_tests, the search
algorithms READ node.state while they search (FRONTIER/WALL/CHECKED checks), so
a fake controller that only records calls would let them loop forever or take
wrong branches. FakeController therefore mirrors GridController.update_node's
state mutation on the backend, while skipping the canvas repaint and the
debug print, and records every call so tests can assert on the visual history.
"""


class FakeController:
    def __init__(self, backend):
        self.backend = backend
        self.updates = []  # every update_node call as (row, col, new_state), in order

    def update_node(self, row, col, new_state):
        self.backend.grid[(row, col)].state = new_state
        self.updates.append((row, col, new_state))

    # -- assertion helpers ---------------------------------------------------

    def final_state(self, row, col):
        """The state a cell ended up in (what the user would see painted)."""
        return self.backend.grid[(row, col)].state

    def cells_in_state(self, state):
        """Positions currently in `state` according to the backend."""
        return {pos for pos, node in self.backend.grid.items() if node.state == state}

    def positions_touched(self, state):
        """Unique positions that were ever set to `state` via update_node."""
        return {(row, col) for row, col, s in self.updates if s == state}

    def states_touched_at(self, row, col):
        """The sequence of states this cell was painted through, oldest first."""
        return [s for r, c, s in self.updates if (r, c) == (row, col)]