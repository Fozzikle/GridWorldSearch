import heapq as hp
from grid_connect import GridController
from node import Node
from node_state import NodeState
from SearchAlgorithms.helper_functions import get_path_from_camefrom, path, is_checked_or_wall

class Dijkstra:
    def __init__(self, controller: GridController, start: Node, end: Node):
        self.controller: GridController = controller
        self.start: Node = start
        self.end: Node = end

    def dijkstra(self):
        # create heapq and distance array
        count:int = 0
        distance = {}
        queue = []
        came_from = {self.start: self.start}
        shortest_path = []

        # set distance of start to 0 and all other elements to infinity
        distance.update({self.start: 0})
        hp.heappush(queue, (distance[self.start], count, self.start))

        # loop through heapq until empty and:
        while len(queue) > 0:
            # popping shortest distance to start
            item_best_current_distance, _, item = hp.heappop(queue)

            if item.state == NodeState.END:
                break

            if item.state != NodeState.START:
                # updating state
                row, col = item.position
                self.controller.update_node(row, col, NodeState.CHECKED)

                if item_best_current_distance > distance[item]:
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
                        hp.heappush(queue, (new_distance, count, n))
                    continue

                if not (is_checked_or_wall(n) or n.state == NodeState.START):
                    row, col = n.position
                    came_from[n] = item
                    distance_from_neighbour = distance[item] + n.weight
                    count += 1
                    hp.heappush(queue, (distance_from_neighbour, count, n))
                    distance.update({n: distance_from_neighbour})
                    if n.state != NodeState.END:
                        self.controller.update_node(row, col, NodeState.FRONTIER)


        # reconstruct shortest path, only if END was reachable from START
        if self.end in came_from:
            found_path = get_path_from_camefrom(came_from, shortest_path, node=came_from[self.end])
            path(self.controller, found_path)
        else:
            print("No path found: END is not reachable from START")
