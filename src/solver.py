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
        Returns the a tuple of
        number of turns, list of zones in the path
        """
        start, end = self.graph.start_hub, self.graph.end_hub
        # Save the best score discoverd so far for every hub
        best = {start: (0, 0)}
        # To remember where we came from when
        # discovering the best path to a hub
        previous: dict[str, str] = {}

        # creates priorityQ used by Djiktra's algo
        queue: list[tuple[int, int, str]] = [(0, 0, start)]

        while queue:
            turns, preference, hub = heappop(queue)
            # ignore outdate entries/already seen paths
            if best[hub] != (turns, preference):
                continue
            if hub == end:
                path = [end]
                while path[-1] != start:
                    path.append(previous[path[-1]])
                return turns, path[::-1]

            for neighbor, capacity in self.links[hub].items():
                # skip any link with 0 capacity
                # skip any hub with 0 space
                if not capacity or self.space.get(neighbor) == 0:
                    continue
                kind = self.graph.hubs[neighbor].zone_type
                cost = 2 if kind == ZoneTypes.RESTRICTED else 1
                score = (turns + cost,
                         preference - int(kind == ZoneTypes.PRIORITY))
                # (2,-1) < (2, 0)
                # (2, 0) < (3,-2)
                if neighbor not in best or score < best[neighbor]:
                    best[neighbor] = score
                    previous[neighbor] = hub
                    heappush(queue, (*score, neighbor))
                    # * unpacks the tuple into separate items
        return 0, []

    def solve(self) -> list[tuple[int, list[str]]]:
        """
        Return each drone's wait at the start and its route through hubs.
        1. Prepare available capacities
        2. Find and reserve routes
        3. Assign every drone a route and departure delay
        4. Return the complete plan
        """
        # How many more drones can use that link
        self.links: dict[str, dict[str, int]] = {}

        # .copy() coz solver decreases capacities while reserving routes
        for a, neighbors in self.network.adjacency.items():
            self.links[a] = neighbors.copy()

        self.space: dict[str, int] = {}

        # How many more drones can fit in an intermediate hub
        for name, hub in self.graph.other_hubs.items():
            if hub.max_drones is not None:
                self.space[name] = hub.max_drones
            else:
                self.space[name] = self.graph.nb_drones

        routes: list[list[str]] = []
        arrivals: list[tuple[int, int, int]] = []

        # Reserve the routes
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

        plan = []
        # Distribute drones
        for _ in range(self.graph.nb_drones):
            arrival, index, wait = heappop(arrivals)
            plan.append((wait, routes[index]))
            heappush(arrivals, (arrival + 1, index, wait + 1))
        return plan
