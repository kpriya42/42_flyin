"""
Schedule simultaneous movements and play them one turn at a time
"""


from model import NetworkGraph, ZoneTypes
from pathfinder import Pathfinder


class Simulation:
    """
    Share the same validated movements between the terminal and Pygame.
    """

    def __init__(self, graph: NetworkGraph) -> None:
        """Plan all departures before playing the first turn."""
        self.network = Pathfinder(graph)
        

    def run(self) -> str:
        """
        Check a simultaneous turn and return its movement line.
        """
        if self.finished:
            return ""
 
