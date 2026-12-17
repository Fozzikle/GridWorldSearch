import math

from node import Node


def euclidean(a: Node, b: Node) -> float:
    """
    Straight-line distance between two nodes.
    """
    return math.dist(a.position, b.position)