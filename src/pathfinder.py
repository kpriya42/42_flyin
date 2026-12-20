"""
Build the traversable network without altering the map shown on screen.
"""

from model import NetworkGraph, ZoneTypes


class Pathfinder:
    """
    Index usable links in both directions and check reachability.
    """

    def __init__(self, graph: NetworkGraph) -> None:
        """
        Keep link capacities alongside the neighboring hub names.
        """
        self.graph = graph
        self.adjacency: dict[str, dict[str, int]] = {}

        # For every accessible hub (non-blocked)
        # create an empty dictionary to store its
        # neighbors and connection capacities later
        for name, hub in graph.hubs.items():
            if hub.zone_type != ZoneTypes.BLOCKED:
                self.adjacency[name] = {}

        for link in graph.connections:
            a, b = link.zone_first, link.zone_next
            if a in self.adjacency and b in self.adjacency:
                self.adjacency[a][b] = link.max_link_capacity
                self.adjacency[b][a] = link.max_link_capacity

    def has_path(self) -> bool:
        """
        Use breadth-first search to test whether the end is reachable.
        """


