"""Static display data for the searchable algorithms.

ALGORITHMS is keyed by int 1..5, matching the 1-5 keybindings:
BFS=1, DFS=2, Dijkstra=3, A*=4, Greedy=5. Keys 6-9 are reserved for future
algorithms and are intentionally unbound (absent from the dict).

Every value is a dict with exactly the keys: name, complexity, frontier,
description, heuristics. ``heuristics`` is None for algorithms that do not
use a heuristic (BFS, DFS, Dijkstra) and a comma-separated string of the
supported names for A* and Greedy.
"""

ALGORITHMS = {
    1: {
        "name": "Breadth-First Search",
        "complexity": "O(V + E) time, O(V) space",
        "frontier": "FIFO queue",
        "description": (
            "Explores the grid in expanding rings, fully checking every cell at "
            "distance d before any cell at distance d + 1. In unweighted grids "
            "the first path it reaches the goal with is always the shortest one."
        ),
        "heuristics": None,
    },
    2: {
        "name": "Depth-First Search",
        "complexity": "O(V + E) time, O(V) space",
        "frontier": "LIFO stack",
        "description": (
            "Dives as deep as it can along one path before backtracking, using a "
            "stack instead of a queue. It will eventually find a path, but with no "
            "optimality guarantee it can wander far from the goal first."
        ),
        "heuristics": None,
    },
    3: {
        "name": "Dijkstra's Algorithm",
        "complexity": "O((V + E) log V) time, O(V) space",
        "frontier": "Priority queue",
        "description": (
            "Expands cells in order of their cheapest known distance from the "
            "start, so it still finds the shortest path on weighted terrain. It "
            "ignores the goal completely, which makes it explore more of the grid "
            "than A* does."
        ),
        "heuristics": None,
    },
    4: {
        "name": "A* Search",
        "complexity": "O((V + E) log V) worst-case time, O(V) space",
        "frontier": "Priority queue",
        "description": (
            "Combines Dijkstra's distance ordering with a heuristic estimate of "
            "the remaining cost, so the search is steered toward the goal. With an "
            "admissible heuristic (never overestimating), the path it returns is "
            "still optimal."
        ),
        "heuristics": "Manhattan, Euclidean",
    },
    5: {
        "name": "Greedy Best-First Search",
        "complexity": "O(V log V) time, O(V) space",
        "frontier": "Priority queue",
        "description": (
            "Orders the frontier purely by the heuristic estimate of the remaining "
            "cost, ignoring how far the search has already travelled. That makes it "
            "fast, but not optimal: it can return a longer path than necessary."
        ),
        "heuristics": "Manhattan, Euclidean",
    },
}