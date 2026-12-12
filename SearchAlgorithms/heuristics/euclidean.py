import math

from node import Node


def euclidean(a: Node, b: Node) -> float:
    """
    Straight-line distance between two nodes. Still admissible on a
    4-direction grid (never overestimates the true step cost), but it is a
    weaker guide than manhattan for step counting and returns floats, so
    manhattan is the better default here.
    """
    return math.dist(a.position, b.position)