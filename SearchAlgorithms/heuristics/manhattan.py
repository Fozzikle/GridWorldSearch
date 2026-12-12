from node import Node


def manhattan(a: Node, b: Node) -> int:
    """
    Manhattan distance between two nodes: |dr| + |dc|.
    Admissible on a 4-direction grid with unit step weights (each step costs
    1 and can only change one of row/col by 1), so A* with this heuristic
    still returns a shortest path.
    """
    (row_a, col_a), (row_b, col_b) = a.position, b.position
    return abs(row_a - row_b) + abs(col_a - col_b)