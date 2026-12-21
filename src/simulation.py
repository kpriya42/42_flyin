"""
Schedule simultaneous movements and play them one turn at a time
"""

from collections import Counter, defaultdict
from model import NetworkGraph, ZoneTypes
from pathfinder import Pathfinder
from solver import Solver


class Simulation:
    """
    Share the same validated movements between the terminal and Pygame.
    """

    def __init__(self, graph: NetworkGraph) -> None:
        """Plan all departures before playing the first turn."""
        self.network = Pathfinder(graph)
        self.reset()
        # [turn_num, [drone_id, target- zone or connection link]]
        self.moves: dict[int, dict[int, str]] = defaultdict(dict)
        plan = Solver(self.network).solve()

        for drone, (wait, path) in enumerate(plan, 1):
            turn = wait
            for a, b in zip(path, path[1:]):
                if graph.hubs[b].zone_type == ZoneTypes.RESTRICTED:
                    turn += 1
                    self.moves[turn][drone] = f"{a}-{b}"
                turn += 1
                self.moves[turn][drone] = b

    @property
    def finished(self) -> bool:
        """Return whether the last delivery has been played."""
        return self.turn == len(self.moves)

    def reset(self) -> None:
        """
        Return to the start without recalculating the schedule.
        """
        graph = self.network.graph
        self.turn = 0
        self.link_usage: Counter[frozenset[str]] = Counter()
        # how many drones are in each zone right now
        self.occupancy = Counter({graph.start_hub: graph.nb_drones})

    def run(self) -> str:
        """
        Check a simultaneous turn and return its movement line.
        """
        if self.finished:
            return ""

        graph = self.network.graph
        moves = self.moves[self.turn + 1]
        # how many drones will be at each target after this turn
        # All active drones advance. Only waiting and delivered drones stay.
        next_counts = Counter(moves.values())
        previous = self.moves.get(self.turn, {})
        links: Counter[frozenset[str]] = Counter()
        waiting = self.occupancy[graph.start_hub]

        for drone, target in moves.items():
            # if source not found in previous, it means
            # it is still at start_hub
            source = previous.get(drone, graph.start_hub)
            if source == graph.start_hub:
                waiting -= 1

            if "-" in source:
                # The connection is freed on arrival.
                if source.split("-")[1] != target:
                    raise RuntimeError("Invalid restricted arrival")
                continue

            destination = target.split("-")[-1]
            pair = frozenset((source, destination))
            links[pair] += 1
            if links[pair] > self.network.adjacency[source][destination]:
                raise RuntimeError(f"Link full: {source}-{destination}")

        for name, count in next_counts.items():
            # choose only zones and not connection names
            if name in graph.hubs and name != graph.end_hub:
                limit = graph.hubs[name].max_drones
                if limit is not None and count > limit:
                    raise RuntimeError(f"Hub full: {name}")

        next_counts[graph.start_hub] = waiting
        next_counts[graph.end_hub] += self.occupancy[graph.end_hub]
        self.occupancy = +next_counts
        self.link_usage = links
        self.turn += 1

        movements = []
        for drone, target in moves.items():
            movement = f"D{drone}-{target}"
            movements.append(movement)

        return " ".join(movements)
