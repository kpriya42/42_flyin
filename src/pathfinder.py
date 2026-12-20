"""
Build the traversable network without altering the map shown on screen.
"""

from model import NetworkGraph


class Pathfinder:
    """Index usable links in both directions and check reachability."""

    def __init__(self, graph: NetworkGraph) -> None:
        """Keep link capacities alongside the neighboring hub names."""
        self.graph = graph


    def has_path(self) -> bool:
        """
        Use breadth-first search to test whether the end is reachable.
        """


