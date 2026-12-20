"""
Find routes and allocate departures by earliest delivery time.
"""

from heapq import heappop, heappush
from model import ZoneTypes
from pathfinder import Pathfinder


class Solver:
    """Reserve enough capacity for each route to launch one drone per turn."""

    def __init__(self, network: Pathfinder) -> None:
        """
        Reject disconnected networks before scheduling.
        """
        self.network = network
        self.graph = network.graph
        if not network.has_path():
            raise ValueError(f"No path from {self.graph.start_hub} "
                             f"to {self.graph.end_hub}")

    def _shortest_path(self) -> tuple[int, list[str]]:
        """
        Run Dijkstra, breaking ties in favor of priority hubs.
        Returns the (number of turns, list of zones in the path)
        """
        start, end = self.graph.start_hub, self.graph.end_hub
        best = {start: (0, 0)}
        previous: dict[str, str] = {}
        queue: list[tuple[int, int, str]] = [(0, 0, start)]

        while queue:
            turns, preference, hub = heappop(queue)

            if best[hub] != (turns, preference):
                continue
            if hub == end:
                path = [end]
                while path[-1] != start:
                    path.append(previous[path[-1]])
                return turns, path[::-1]

            for neighbor, capacity in self.links[hub].items():

                if not capacity or self.space.get(neighbor) == 0:
                    continue
                kind = self.graph.hubs[neighbor].zone_type
                cost = 2 if kind == ZoneTypes.RESTRICTED else 1
                score = (turns + cost,
                         preference - int(kind == ZoneTypes.PRIORITY))

                if neighbor not in best or score < best[neighbor]:
                    best[neighbor] = score
                    previous[neighbor] = hub
                    heappush(queue, (*score, neighbor))
        return 0, []

    def solve(self) -> list[tuple[int, list[str]]]:
        """
        Return each drone's wait at the start and its route through hubs.
        """
        self.links: dict[str, dict[str, int]] = {}

        for a, neighbors in self.network.adjacency.items():
            self.links[a] = neighbors.copy()

        self.space: dict[str, int] = {}

        for name, hub in self.graph.other_hubs.items():
            if hub.max_drones is not None:
                self.space[name] = hub.max_drones
            else:
                self.space[name] = self.graph.nb_drones

        routes: list[list[str]] = []
        arrivals: list[tuple[int, int, int]] = []

        for index in range(self.graph.nb_drones):
            duration, path = self._shortest_path()
            if not path:
                break
            for a, b in zip(path, path[1:]):
                self.links[a][b] -= 1
                self.links[b][a] -= 1
                if b in self.space:
                    self.space[b] -= 1
            routes.append(path)
            heappush(arrivals, (duration, index, 0))

        plan: list = []
        for _ in range(self.graph.nb_drones):
            arrival, index, wait = heappop(arrivals)
            plan.append((wait, routes[index]))
            heappush(arrivals, (arrival + 1, index, wait + 1))
        return plan
