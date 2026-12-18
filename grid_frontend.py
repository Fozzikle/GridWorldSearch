from node_state import NodeState


class GridFrontEnd:
    # Dark-theme cell styling (colours are owned by grid_connect.py; the initial
    # fill here matches the OFF state so cells look right before the first update).
    _INITIAL_FILL = "#26304a"
    _CELL_OUTLINE = "#1e2740"
    _LETTER_FILL = "#0b0f1a"
    _LETTER_FONT = ("TkDefaultFont", 10, "bold")
    _LETTERS = {NodeState.START: "S", NodeState.END: "G"}
    # Weight labels: small, light, pinned to the cell's bottom-right corner so
    # they never collide with the centred S/G lettering on any cell size.
    _WEIGHT_FILL = "#e6e9f2"
    _WEIGHT_FONT = ("TkDefaultFont", 8, "bold")

    def __init__(self, canvas, rows: int, cols: int, cell_size: int):
        self.canvas = canvas
        self.rows = rows
        self.cols = cols
        self.cell_size = cell_size
        # Current canvas dimensions in pixels; cells stretch to fill them on
        # resize() — uniformly: cells stay square and the grid stays centred
        # in the canvas (leftover space becomes background margin).
        self.width = float(canvas.cget("width"))
        self.height = float(canvas.cget("height"))
        self.id_map = {}
        self.text_map = {}
        self.weight_map = {}

        # Creating grid of rectangles with grid-line outlines
        for i in range(rows):
            for j in range(cols):
                x1, y1, x2, y2 = self._bounds(i, j)

                cell_id = canvas.create_rectangle(x1, y1, x2, y2,
                                                  fill=self._INITIAL_FILL,
                                                  outline=self._CELL_OUTLINE)
                self.id_map[(i, j)] = cell_id

    # --- layout helpers (single source of truth for cell geometry) -------

    def _scale(self) -> tuple[float, float, float]:
        """Uniform cell size and centring offsets, derived from the current
        canvas dimensions: the grid scales to fit inside the canvas (cells
        stay square) and stays centred on both axes.
        :return: (cell_px, offset_x, offset_y)
        """
        cell = min(self.width / self.rows, self.height / self.cols)
        return cell, (self.width - cell * self.rows) / 2, (self.height - cell * self.cols) / 2

    def _bounds(self, row: int, col: int) -> tuple[float, float, float, float]:
        """Canvas coordinates (x1, y1, x2, y2) of cell (row, col), derived
        from the live canvas dimensions so the whole grid stretches on resize().
        Float coordinates are fine — the grid-line outlines hide the seams."""
        cell, offset_x, offset_y = self._scale()
        return (offset_x + row * cell, offset_y + col * cell,
                offset_x + (row + 1) * cell, offset_y + (col + 1) * cell)

    def cell_at(self, x: float, y: float):
        """Maps canvas coordinates to a (row, col) cell using the same geometry
        as _bounds(), so clicks/dragging stay accurate at any window size.
        :return: (row, col), or None if the point lies outside the grid
        """
        cell, offset_x, offset_y = self._scale()
        if cell <= 0:
            return None
        row = int((x - offset_x) / cell)
        col = int((y - offset_y) / cell)
        if not (0 <= row < self.rows and 0 <= col < self.cols):
            return None
        return row, col

    def _letter_pos(self, row: int, col: int) -> tuple[float, float]:
        """Cell centre — where the S/G letter is anchored."""
        x1, y1, x2, y2 = self._bounds(row, col)
        return (x1 + x2) / 2, (y1 + y2) / 2

    def _weight_pos(self, row: int, col: int) -> tuple[float, float]:
        """A couple of pixels inside the cell's bottom-right corner — where
        the weight label is anchored (created with anchor="se", so the given
        (x, y) is the label's bottom-right corner)."""
        _, _, x2, y2 = self._bounds(row, col)
        return x2 - 2, y2 - 2

    def _layout_text(self, row: int, col: int) -> None:
        """Re-anchors a cell's S/G and weight text items to its current
        bounds; called on creation and from resize()."""
        text_id = self.text_map.get((row, col))
        if text_id is not None:
            self.canvas.coords(text_id, *self._letter_pos(row, col))
        weight_id = self.weight_map.get((row, col))
        if weight_id is not None:
            self.canvas.coords(weight_id, *self._weight_pos(row, col))

    def resize(self, width: float, height: float) -> None:
        """Stretches every cell rectangle and re-anchors every text item to
        the new canvas dimensions; called by the app's <Configure> handler."""
        self.width = float(width)
        self.height = float(height)
        for (row, col), cell_id in self.id_map.items():
            self.canvas.coords(cell_id, *self._bounds(row, col))
        for key in set(self.text_map) | set(self.weight_map):
            self._layout_text(key[0], key[1])

    # --- state drawing ---------------------------------------------------

    def set_state(self, row: int, col: int, colour: str, state: NodeState = None,
                  weight: int = 1) -> None:
        """
        Sets the visual state of a given cell: recolours its rectangle and manages
        the S/G lettering and the weight label. This is the controller's single
        draw entry point.
        :param row: length of rows
        :param col: length of columns
        :param colour: the fill colour for the cell rectangle
        :param state: the new NodeState of the cell, so the frontend knows when to
                      create/reposition/remove the "S" (START) or "G" (END) text
                      item. Optional for backward compatibility; when omitted no
                      lettering is created or removed.
        :param weight: the cell's current weight; a small number label is drawn
                       in the cell corner while weight > 1 (and the cell is not
                       a WALL). Defaults to 1 (no label).
        :return None:
        """
        try:
            cell_id = self.id_map[(row, col)]
        except KeyError:
            print("Failed to set state!")
            print(f"passed row: {row} col: {col} colour: {colour} state: {state}")
            exit(1)
        self.canvas.itemconfig(cell_id, fill=colour)
        self._update_lettering(row, col, state)
        self._update_weight_label(row, col, state, weight)
        return

    def _update_lettering(self, row: int, col: int, state: NodeState) -> None:
        """
        Keeps the per-cell text item in sync with the cell's state: creates it when
        the cell becomes START/END, reconfigures its letter if the state changes
        between them, and deletes it when the cell leaves both states.
        :param row: the cell's row
        :param col: the cell's column
        :param state: the cell's current state (may be None)
        :return None:
        """
        key = (row, col)
        text_id = self.text_map.get(key)
        letter = self._LETTERS.get(state)

        if letter is None:
            if text_id is not None:
                self.canvas.delete(text_id)
                del self.text_map[key]
            return

        if text_id is None:
            x, y = self._letter_pos(row, col)
            text_id = self.canvas.create_text(x, y, text=letter,
                                              fill=self._LETTER_FILL,
                                              font=self._LETTER_FONT)
            self.text_map[key] = text_id
        else:
            self.canvas.itemconfig(text_id, text=letter)

    def _update_weight_label(self, row: int, col: int, state: NodeState,
                             weight: int) -> None:
        """
        Keeps the per-cell weight number in sync: created while the cell's
        weight is > 1 and it is not a WALL, reconfigured when the weight
        changes, deleted when the cell drops back to weight 1 or becomes a
        WALL. Driven by weight rather than search state, so the number stays
        visible while the cell is painted FRONTIER/CHECKED/SHORTEST.
        :param row: the cell's row
        :param col: the cell's column
        :param state: the cell's current state
        :param weight: the cell's current weight
        :return None:
        """
        key = (row, col)
        weight_id = self.weight_map.get(key)

        if weight <= 1 or state is NodeState.WALL:
            if weight_id is not None:
                self.canvas.delete(weight_id)
                del self.weight_map[key]
            return

        if weight_id is None:
            x, y = self._weight_pos(row, col)
            weight_id = self.canvas.create_text(x, y, text=str(weight),
                                                fill=self._WEIGHT_FILL,
                                                font=self._WEIGHT_FONT,
                                                anchor="se")
            self.weight_map[key] = weight_id
        else:
            self.canvas.itemconfig(weight_id, text=str(weight))