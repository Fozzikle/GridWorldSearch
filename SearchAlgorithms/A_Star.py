import heapq as hp
from grid_connect import GridController
from node import Node
from node_state import NodeState
from SearchAlgorithms.helper_functions import get_path_from_camefrom, path, is_checked_or_wall
from SearchAlgorithms.heuristics.manhattan import manhattan


class A_Star:
    def __init__(self, controller: GridController, start: Node, end: Node,
                 heuristic=manhattan):
        self.controller: GridController = controller
        self.heuristic = heuristic  # defaults to manhattan; UI can pass another later
        self.start: Node = start
        self.end: Node = end

    def a_star(self):
        # create heapq and distance array; heap entries are (f, count, node)
        # where f = g + h (cost so far + estimate to END), tie-broken by count
        # so equal-f entries pop first-in, same as dijkstra
        count: int = 0
        distance = {}
        queue = []
        came_from = {self.start: self.start}
        shortest_path = []

        # set distance of start to 0 and all other elements to infinity
        distance.update({self.start: 0})
        hp.heappush(queue, (self.heuristic(self.start, self.end), count, self.start))

        # loop through heapq until empty and:
        while len(queue) > 0:
            # popping most promising node (smallest estimated total cost)
            item_best_current_f, _, item = hp.heappop(queue)

            if item.state == NodeState.END:
                break

            if item.state != NodeState.START:
                # updating state
                row, col = item.position
                self.controller.update_node(row, col, NodeState.CHECKED)

                # stale entry: the f we popped came from a worse g than we now
                # know, since h is fixed per node
                if item_best_current_f > distance[item] + self.heuristic(item, self.end):
                    continue

            # add neighbours to queue
            neighbours = [item.next_up, item.next_down, item.next_left, item.next_right]
            for n in neighbours:
                if n is None:
                    continue

                # check frontier's distance and update if better is found
                if n in distance:
                    new_distance = distance[item] + n.weight
                    if new_distance < distance[n]:
                        distance.update({n: new_distance})
                        came_from[n] = item
                        count += 1
                        hp.heappush(queue, (new_distance + self.heuristic(n, self.end), count, n))
                    continue

                if not (is_checked_or_wall(n) or n.state == NodeState.START):
                    row, col = n.position
                    came_from[n] = item
                    distance_from_neighbour = distance[item] + n.weight
                    count += 1
                    hp.heappush(queue, (distance_from_neighbour + self.heuristic(n, self.end), count, n))
                    distance.update({n: distance_from_neighbour})
                    if n.state != NodeState.END:
                        self.controller.update_node(row, col, NodeState.FRONTIER)


        # reconstruct shortest path, only if END was reachable from START
        if self.end in came_from:
            found_path = get_path_from_camefrom(came_from, shortest_path, node=came_from[self.end])
            path(self.controller, found_path)
        else:
            print("No path found: END is not reachable from START")