"""Headless terrain helpers: perfect-maze generation and random weights.

Pure Python, no tkinter — everything here is testable without a GUI.
Both functions operate on a `GridBackEnd` (dict of nodes keyed by (row, col)
tuples) and only mutate node `state` / `weight` attributes.
"""

import random

from node_state import NodeState


def _snap_to_room(value, limit):
    """Clamp ``value`` and round it to the nearest odd coordinate in [1, limit].

    Room cells live at odd,odd coordinates (1, 3, ..., 23 on a 25x25 grid),
    so any supplied start/end is snapped to the nearest room cell.
    """
    value = max(1, min(limit - 1, int(value)))
    return value if value % 2 else value + 1


def generate_maze(grid, start, end, rng=None):
    """Carve a perfect maze with a recursive backtracker.

    Rooms sit at odd,odd coordinates (12x12 = 144 rooms on a 25x25 grid);
    corridors are carved between adjacent visited rooms and every other cell
    stays WALL. Any pre-existing START/END placement is cleared (the whole
    grid is set to WALL first, then rooms/corridors are carved as OFF), and
    the supplied ``start``/``end`` are snapped to the nearest room cell and
    re-stamped with START/END afterwards.

    :param grid: GridBackEnd to carve into.
    :param start: (row, col) of the current START placement.
    :param end: (row, col) of the current END placement.
    :param rng: optional random.Random for reproducible mazes.
    :return: ((start_row, start_col), (end_row, end_col)) — the snapped
        positions actually stamped into the grid, so the caller can update
        its own placement.
    """
    if rng is None:
        rng = random.Random()

    rows = max(row for row, _ in grid.grid) + 1
    cols = max(col for _, col in grid.grid) + 1
    room_rows = range(1, rows - 1, 2)   # 1, 3, ..., 23 on a 25x25 grid
    room_cols = range(1, cols - 1, 2)
    last_room = list(room_rows)[-1]

    # Everything WALL first — this also wipes any old START/END/FRONTIER/etc.
    for node in grid.grid.values():
        node.state = NodeState.WALL

    # Recursive backtracker over the room lattice.
    first_room = (room_rows[0], room_cols[0])
    grid.grid[first_room].state = NodeState.OFF
    visited = {first_room}
    stack = [first_room]
    while stack:
        row, col = stack[-1]
        neighbours = [
            (row + dr, col + dc)
            for dr, dc in ((2, 0), (-2, 0), (0, 2), (0, -2))
            if 1 <= row + dr <= last_room
            and 1 <= col + dc <= last_room
            and (row + dr, col + dc) not in visited
        ]
        if neighbours:
            next_row, next_col = rng.choice(neighbours)
            # Carve the corridor cell between the two rooms, then the room.
            grid.grid[row + (next_row - row) // 2, col + (next_col - col) // 2].state = NodeState.OFF
            grid.grid[next_row, next_col].state = NodeState.OFF
            visited.add((next_row, next_col))
            stack.append((next_row, next_col))
        else:
            stack.pop()

    # Snap the supplied placements to the nearest room cells.
    start_row = _snap_to_room(start[0], last_room + 1)
    start_col = _snap_to_room(start[1], last_room + 1)
    end_row = _snap_to_room(end[0], last_room + 1)
    end_col = _snap_to_room(end[1], last_room + 1)
    if (start_row, start_col) == (end_row, end_col):
        # START and END can't share a cell — nudge END to the next room.
        end_row = end_row + 2 if end_row + 2 <= last_room else end_row - 2

    grid.grid[start_row, start_col].state = NodeState.START
    grid.grid[end_row, end_col].state = NodeState.END
    return (start_row, start_col), (end_row, end_col)


def assign_weights(grid, rng=None):
    """Set ``node.weight`` to a random int 1-9 on every non-WALL cell.

    WALL cells keep weight 1. ``node.weight`` already feeds Dijkstra/A*
    relaxation, so no algorithm changes are needed.

    :param grid: GridBackEnd to weight.
    :param rng: optional random.Random for reproducible weights.
    """
    if rng is None:
        rng = random.Random()
    for node in grid.grid.values():
        if node.state == NodeState.WALL:
            node.weight = 1
        else:
            node.weight = rng.randint(1, 9)