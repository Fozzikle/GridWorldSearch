from node import Node


def manhattan(a: Node, b: Node) -> int:
    """
    Manhattan distance between two nodes: |dr| + |dc|.
    """
    (row_a, col_a), (row_b, col_b) = a.position, b.position
    return abs(row_a - row_b) + abs(col_a - col_b)