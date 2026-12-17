import heapq as hp
from grid_connect import GridController
from node import Node
from node_state import NodeState
from SearchAlgorithms.helper_functions import get_path_from_camefrom, path, is_checked_or_wall
from SearchAlgorithms.heuristics.manhattan import manhattan


class Greedy:
    def __init__(self, controller: GridController, start: Node, end: Node,
                 heuristic=manhattan):
        self.controller: GridController = controller
        self.heuristic = heuristic  # defaults to manhattan; UI can pass another later
        self.start: Node = start
        self.end: Node = end

    def greedy(self):
        count: int = 0
        queue = []
        came_from = {self.start: self.start}
        shortest_path = []

        hp.heappush(queue, (self.heuristic(self.start, self.end), count, self.start))

        # loop through heapq until END is popped or the queue empties
        while len(queue) > 0:
            # popping the node closest to the goal (smallest heuristic)
            _, _, item = hp.heappop(queue)

            if item.state == NodeState.END:
                break

            if is_checked_or_wall(item):
                continue

            if item.state != NodeState.START:
                row, col = item.position
                self.controller.update_node(row, col, NodeState.CHECKED)

            # add neighbours to queue, keyed by their heuristic to END
            neighbours = [item.next_up, item.next_down, item.next_left, item.next_right]
            for n in neighbours:
                if n is None:
                    continue

                if is_checked_or_wall(n) or n.state == NodeState.FRONTIER or n.state == NodeState.START:
                    continue

                row, col = n.position
                came_from[n] = item
                count += 1
                hp.heappush(queue, (self.heuristic(n, self.end), count, n))
                if n.state != NodeState.END:
                    self.controller.update_node(row, col, NodeState.FRONTIER)

        # reconstruct the path, only if END was reachable from START
        if self.end in came_from:
            found_path = get_path_from_camefrom(came_from, shortest_path, node=came_from[self.end])
            path(self.controller, found_path)
        else:
            print("No path found: END is not reachable from START")