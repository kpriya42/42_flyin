"""
Find routes and allocate departures by earliest delivery time.
"""

from heapq import heappop, heappush
from model import ZoneTypes
from pathfinder import Pathfinder


class Solver:
    """Reserve enough capacity for each route to launch one drone per turn."""

    def __init__(self, network: Pathfinder) -> None:
        """Reject disconnected networks before scheduling."""
        self.network = network
        self.graph = network.graph
        if not network.has_path():
            raise ValueError(f"No path from {self.graph.start_hub} "
                             f"to {self.graph.end_hub}")

    def _shortest_path(self) -> tuple[int, list[str]]:
        """
        Run Dijkstra, breaking ties in favor of priority hubs.
        """

    def solve(self) -> list[tuple[int, list[str]]]:
        """
        Return each drone's wait at the start and its route through hubs.
        """
