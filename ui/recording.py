from grid_connect import GridController


class RecordingController(GridController):
    """A GridController subclass that supports record-then-replay animation.

    While ``self.recording`` is True, every ``update_node`` call is appended to
    ``self.event_log`` as a ``(row, col, new_state)`` tuple and the backend node
    state is updated, but nothing is drawn on the frontend. While recording is
    off, ``update_node`` behaves exactly like ``GridController.update_node``
    (model + canvas) and appends nothing to the log.

    This module is pure Python: the frontend arrives injected and no tkinter is
    imported here, so tests can use a stand-in frontend.
    """

    def __init__(self, frontend, backend):
        super().__init__(frontend, backend)
        self.recording = False
        self.event_log = []

    def update_node(self, row: int, col: int, new_state) -> None:
        """Record the event (backend only) or apply it normally (backend + canvas)."""
        if self.recording:
            self.backend.grid[(row, col)].state = new_state
            self.event_log.append((row, col, new_state))
        else:
            # Delegates to the base class so behaviour stays identical:
            # backend state update, colour lookup and frontend draw.
            super().update_node(row, col, new_state)

    def clear_log(self) -> None:
        """Empty the event log (e.g. before starting a new run)."""
        self.event_log.clear()