import os
import sys
import argparse
from pathlib import Path
from parser import ConfigParser, ParseError
from simulation import Simulation

MAPS_DIR = Path(__file__).resolve().parents[1] / "maps"


def printerrmsg(message: str) -> None:
    """Report a fatal error on stderr."""
    print(f"Error: {message}", file=sys.stderr)
    sys.exit(1)


class Fly_in:
    """Run the selected map in the terminal or interactive display."""

    def __init__(self, filepath: Path | None) -> None:
        """Store an optional startup map."""
        self.configpath = filepath

    def run(self, headless: bool = False) -> None:
        """Play a map immediately or open the map selector."""
        graph = (ConfigParser(self.configpath).parsetxt()
                 if self.configpath else None)
        if headless:
            if graph is None:
                raise ValueError("--headless requires a map file")
            simulation = Simulation(graph)
            while not simulation.finished:
                print(simulation.run())
            return
        os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
        import pygame
        from visualizer import PygVisualizer

        pygame.init()
        try:
            pygame.display.set_caption("Fly-in | Drone simulation")
            width, height = pygame.display.get_desktop_sizes()[0]
            size = int(width * .94), int(height * .88)
            screen = pygame.display.set_mode(size, pygame.RESIZABLE)
            PygVisualizer(screen, MAPS_DIR).run(self.configpath, graph)
        finally:
            pygame.quit()


def main() -> None:
    """Parse command-line options and start Fly-in."""
    parser = argparse.ArgumentParser(description="Simulate a Fly-in network")
    parser.add_argument("--headless", action="store_true",
                        help="Print all turns without opening Pygame")
    parser.add_argument("map_file", nargs="?", type=Path,
                        help="Path to the map file "
                        "(omit it to choose from a menu)")
    args = parser.parse_args()
    map_path = args.map_file

    try:
        game = Fly_in(map_path)
        game.run(args.headless)
    except (ParseError, OSError, ValueError, RuntimeError) as error:
        printerrmsg(str(error))
    except ImportError:
        printerrmsg("Missing dependencies - run 'make install'.")
    return


if __name__ == "__main__":
    main()
