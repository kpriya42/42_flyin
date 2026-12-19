import sys
import argparse
from pathlib import Path
from parser import ConfigParser, ParseError

MAPS_DIR = Path(__file__).resolve().parents[1] / "maps"


def printerrmsg(message: str) -> None:
    print(f"Error: {message}", file=sys.stderr)
    sys.exit(1)


class Fly_in:
    def __init__(self, filepath: Path | None) -> None:
        self.configpath = filepath

    def run(self) -> None:
        """Preview a map without starting the solver."""
        graph = (ConfigParser(self.configpath).parsetxt()
                 if self.configpath else None)
        import pygame
        from visualizer import PygVisualizer

        pygame.init()
        try:
            pygame.display.set_caption("Fly-in | Network preview")
            width, height = pygame.display.get_desktop_sizes()[0]
            size = int(width * .94), int(height * .88)
            screen = pygame.display.set_mode(size, pygame.RESIZABLE)
            PygVisualizer(screen, MAPS_DIR).run(self.configpath, graph)
        finally:
            pygame.quit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Preview a Fly-in network")
    parser.add_argument("map_file", nargs="?", type=Path,
                        help="Path to the map file "
                        "(omit it to choose from a menu)")
    args = parser.parse_args()
    map_path = args.map_file

    try:
        game = Fly_in(map_path)
        game.run()
    except (ParseError, OSError, ValueError, RuntimeError) as error:
        printerrmsg(str(error))
    except ImportError:
        printerrmsg("Missing dependencies - run 'make install'.")
    return


if __name__ == "__main__":
    main()
