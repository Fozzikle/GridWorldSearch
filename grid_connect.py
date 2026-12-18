from node_state import NodeState


class GridController:
    def __init__(self, frontend,  backend):
        self.frontend = frontend
        self.backend = backend

    # Dark-palette colour map for node states (painted by grid_frontend.py)
    __colour_map = {
        NodeState.OFF: "#26304a",
        NodeState.WALL: "#0b0f1a",
        NodeState.START: "#3ddc6a",
        NodeState.END: "#f05a6e",
        NodeState.FRONTIER: "#2ec4a6",
        NodeState.CHECKED: "#5b6fc0",
        NodeState.SHORTEST: "#ffd23f"
    }

    # Weighted-terrain colour: painted instead of OFF when a cell's weight > 1.
    __terrain_colour = "#9a7040"

    def get_colour_map(self) -> dict:
        return self.__colour_map

    def _colour_for(self, node, new_state: NodeState) -> str:
        """
        Resolves the frontend colour for a node that has just been assigned `new_state`.
        An OFF cell carrying a terrain weight (> 1) is painted with the terrain colour
        instead of the plain empty colour, so weighted terrain stays visible until the
        cell's weight is reset.
        :param node: the Node object whose weight is consulted
        :param new_state: the state just applied to the node
        :return: the colour string for the frontend
        """
        if new_state is NodeState.OFF and node.weight > 1:
            return self.__terrain_colour
        return self.__colour_map[new_state]

    def update_node(self, row: int, col: int, new_state: NodeState) -> None:
        """
        This function updates the frontend and backend grids such that each cell's states are reflective in both.
        Takes in the positional coordinates of row and column and applies the new state to the backend cell and updates
        the rectangle's colour of the frontend based on the colour mapping defined in the file grid_connect.py.
        The state is also handed to the frontend so it can manage the S/G lettering.
        :param row: length of rows
        :param col: length of columns
        :param new_state: the new state of the cell (refer to class NodeState)
        :return None:
        """
        node = self.backend.grid[(row, col)]
        node.state = new_state
        updated_colour: str = self._colour_for(node, new_state)
        self.frontend.set_state(row, col, updated_colour, new_state, node.weight)
        return

    def reset_grid(self, row: int, col: int, state: NodeState) -> None:
        """
        This function resets the state of all nodes to a parsed state.
        :param row: length of rows
        :param col: length of columns
        :param state: the new state of the cell (refer to class NodeState)
        :return:
        """
        for i in range(row):
            for j in range(col):
                node = self.backend.grid[i, j]
                node.state = state
                self.frontend.set_state(i, j, self._colour_for(node, state), state, node.weight)
        return