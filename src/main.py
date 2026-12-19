import sys
import pygame
import argparse
from pathlib import Path
from parse import ConfigParser, ParseError
from simulation import Simulation
from visualizer import PygVisualizer, PygMenu

MAPS_DIR = Path(__file__).parent / "maps"


def printerrmsg(message: str) -> None:
    print(f"Error: {message}", file=sys.stderr)
    sys.exit(1)


class Fly_in:
    def __init__(self, filepath: str | None) -> None:
        self.configpath = filepath

    def run(self):
        pygame.init()
        screen = pygame.display.set_mode()
        menu = PygMenu(MAPS_DIR)
        choice = self.configpath
        try:
            while True:
                if choice is None:
                    choice = menu.run(screen)
                    if choice is None:
                        break
                print(f"--- {choice.name} ---")
                try:
                    if not choice.is_file():
                        raise ValueError(
                            f"Map file '{choice}'not found or is not a file.")
                    parser = ConfigParser(choice)
                    route_map = parser.parsetxt()
                    simulator = Simulation(route_map)
                    simulator.run()
                except (ParseError, ValueError, OSError,
                        UnicodeDecodeError) as error:
                    menu.error = f"{choice.name}: {error}"
                    choice = None
                    continue
                menu.error = ""
                viz = PygVisualizer(simulator, route_map)
                if not viz.run(screen):
                    break
                if not viz.restart:
                    choice = None
        finally:
            pygame.quit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the fly-in simulation")
    parser.add_argument("map_file", nargs="?", default=None,
                        help="Path to the map file"
                        "(omit it to choose from a menu)")
    args = parser.parse_args()

    map_path = args.map_file

    try:
        game = Fly_in(map_path)
        game.run()
    except (OSError, ValueError, RuntimeError) as error:
        printerrmsg(str(error))
    except ImportError:
        printerrmsg("Missing dependencies - run 'make install'.")
    return


if __name__ == "__main__":
    main()
