"""Interactive Fly-in network and turn playback."""

from collections.abc import Callable
from functools import lru_cache
from pathlib import Path

import pygame as pg

from model import NetworkGraph
from parser import ConfigParser, ParseError
from simulation import Simulation

Point = tuple[int, int]
INK = "#e8f1ff"
MUTED = "#a3b7ce"
ACCENT = "#59e1ca"
PANEL = "#17263b"
BACKGROUND = "#0e1929"


class PygVisualizer:
    """Select maps and display a snapshot of drone occupancy."""

    footer_height = 54
    row_height = 36

    def __init__(
        self, screen: pg.Surface, directory: Path,
        on_simulate: Callable[[NetworkGraph], None] | None = None,
    ) -> None:
        """Initialize the map selector and playback controls."""
        self.on_simulate = on_simulate
        self.simulation: Simulation | None = None
        self.playing = False
        self.next_turn = 0
        self.sim_button = pg.Rect(0, 14, 204, 40)
        self.screen = screen
        self.directory = directory
        self.files = sorted(directory.rglob("*.txt"))
        self.open = False
        self.offset = 0
        self.button = pg.Rect(130, 14, 440, 40)
        self.title = "Choose a map"
        self.font = pg.font.Font(None, 23)
        self.small = pg.font.Font(None, 18)
        asset = directory.parent / "assets" / "drone.png"
        self.drone = pg.image.load(asset).convert_alpha()
        self.graph: NetworkGraph | None = None
        self.message = ("Choose a map above to view its network"
                        if self.files else "No .txt maps found")
        self.positions: dict[str, Point] = {}
        self.occupancy: dict[str, int] = {}

        self.resize()

    def resize(self) -> None:
        """Keep the menu and network inside the current window."""
        self.size = width, height = self.screen.get_size()
        space = width - self.button.left - self.sim_button.width - 28
        self.button.width = max(40, min(440, space))
        self.sim_button.left = self.button.right + 12
        self.menu_right = min(self.button.left + 440, width - 16)
        available = height - self.footer_height - self.button.bottom
        self.limit = max(0, available // self.row_height)
        self.offset = min(self.offset, max(0, len(self.files) - self.limit))
        if self.graph:
            self.layout(self.graph)

    @staticmethod
    @lru_cache(maxsize=128)
    def sphere(tint: str, radius: int) -> pg.Surface:
        """Shade a sphere from the upper left and soften its edges."""
        try:
            base = pg.Color(tint)
        except ValueError:
            base = pg.Color("#6995c7")
        r = radius * 3
        surface = pg.Surface((2 * r, 2 * r), pg.SRCALPHA)
        shade = base.lerp(pg.Color("#060d22"), .72)
        light = base.lerp(pg.Color("#ffffff"), .45)
        for i in range(r, 0, -1):
            t = 1 - i / r
            offset = round(.38 * r * t)
            color = (shade.lerp(base, t / .45) if t < .45
                     else base.lerp(light, (t - .45) / .55))
            pg.draw.circle(surface, color, (r - offset, r - offset), i)
        pg.draw.circle(surface, light, (r, r), r, 2)
        pg.draw.ellipse(surface, light.lerp(pg.Color("white"), .72),
                        (r * .48, r * .39, r * .42, r * .22))
        return pg.transform.smoothscale(surface, (2 * radius, 2 * radius))

    def label(self, path: Path) -> str:
        """Distinguish files with identical names in different folders."""
        if path.is_relative_to(self.directory):
            return str(path.relative_to(self.directory))
        return path.name

    def select(self, path: Path, graph: NetworkGraph | None = None) -> None:
        """Load the selected network and reset to turn zero."""
        self.simulation = None
        self.playing = False
        self.title = self.label(path)
        try:
            self.graph = graph or ConfigParser(path).parsetxt()
            self.simulation = Simulation(self.graph)
        except (ParseError, ValueError, OSError) as error:
            self.graph = None
            self.message = str(error)
            return
        print(f"----------- Loaded {self.title} -----------")
        self.occupancy = {self.graph.start_hub: self.graph.nb_drones}
        self.layout(self.graph)

    def layout(self, graph: NetworkGraph) -> None:
        """Fit each axis independently, centering single rows or columns."""
        width, height = self.screen.get_size()
        xs = [hub.x for hub in graph.hubs.values()]
        ys = [hub.y for hub in graph.hubs.values()]
        dx, dy = max(xs) - min(xs), max(ys) - min(ys)
        sx = (width - 140) / dx if dx else width
        sy = (height - 270) / dy if dy else height
        self.radius = min(40, max(3, int(min(sx, sy) * .35)))
        size = int(self.radius * 1.4)
        self.icon = pg.transform.smoothscale(self.drone, (size, size))
        left, bottom = min(xs), min(ys)
        self.positions = {
            name: (round(70 + (hub.x - left) * sx) if dx else width // 2,
                   round(height - 128 - (hub.y - bottom) * sy)
                   if dy else height // 2)
            for name, hub in graph.hubs.items()
        }

    def text(self, value: str, pos: Point, color: str = INK,
             small: bool = False, centered: bool = False) -> None:
        """Draw a line of interface text."""
        font = self.small if small else self.font
        surface = font.render(value, True, color)
        rect = surface.get_rect()
        if centered:
            rect.center = pos
            if small and len(value) > 1:
                pg.draw.rect(self.screen, BACKGROUND, rect.inflate(4, 2))
        else:
            rect.midleft = pos
        self.screen.blit(surface, rect)

    def draw_network(self, graph: NetworkGraph, mouse: Point) -> None:
        """Draw links, zone colors, endpoint rings and current drones."""
        for link in graph.connections:
            pg.draw.line(self.screen, "#506783",
                         self.positions[link.zone_first],
                         self.positions[link.zone_next],
                         min(5, 1 + link.max_link_capacity))

        detail = "Hover over a hub for details"
        if self.simulation:
            sim = self.simulation
            delivered = self.occupancy.get(graph.end_hub, 0)
            detail = (f"Turn {sim.turn}/{len(sim.moves)}     "
                      f"Delivered {delivered}/{graph.nb_drones}")
            for location, count in self.occupancy.items():
                if "-" in location:
                    a, b = location.split("-")
                    x1, y1 = self.positions[a]
                    x2, y2 = self.positions[b]
                    mid = ((x1 + x2) // 2, (y1 + y2) // 2)
                    self.screen.blit(self.icon, self.icon.get_rect(center=mid))
                    if count > 1:
                        self.text(f"x{count}", mid, ACCENT, True, True)
        for name, hub in graph.hubs.items():
            pos = x, y = self.positions[name]
            start = name == graph.start_hub
            end = name == graph.end_hub
            hover = (not self.open and
                     pg.Vector2(pos).distance_to(mouse) <= self.radius + 5)
            if hover:
                capacity = hub.max_drones or "unlimited"
                detail = (f"{name}   /   {hub.zone_type.value}   /   "
                          f"capacity {capacity}   /   "
                          f"{self.occupancy.get(name, 0)} drones")
            shadow = x, y + max(2, self.radius // 8)
            pg.draw.circle(self.screen, "#060d19", shadow, self.radius)
            if start or end or hover:
                ring = ACCENT if start else "#ffcf70" if end else INK
                pg.draw.circle(self.screen, ring, pos, self.radius + 5, 2)
            orb = self.sphere(hub.color or "#6995c7", self.radius)
            self.screen.blit(orb, orb.get_rect(center=pos))
            count = self.occupancy.get(name, 0)
            if count:
                self.screen.blit(self.icon, self.icon.get_rect(center=pos))
            elif hub.zone_type.value != "normal":
                mark = {"blocked": "X", "restricted": "2", "priority": "+"}
                pg.draw.circle(self.screen, BACKGROUND, pos, 9)
                self.text(mark[hub.zone_type.value], pos, INK, True, True)
            if start or end or self.small.size(name)[0] < self.radius * 2.7:
                self.text(name, (x, y + self.radius + 17), INK, True, True)
            if start or end or count:
                tag = "START" if start else "END" if end else ""
                if count:
                    tag += f"  x{count}"
                self.text(tag, (x, y - self.radius - 19), INK, True, True)

        width, height = self.size
        middle = height - self.footer_height // 2
        legend = "+  Priority       2  Restricted       X  Blocked"
        legend_x = width - self.font.size(legend)[0] - 24
        self.text(detail, (24, middle), MUTED)
        if legend_x > self.font.size(detail)[0] + 48:
            self.text(legend, (legend_x, middle), MUTED)
        stats = (f"{graph.nb_drones} drones      {len(graph.hubs)} hubs"
                 f"      {len(graph.connections)} links")
        stats_x = width - self.font.size(stats)[0] - 24
        if stats_x > self.sim_button.right + 12:
            self.text(stats, (stats_x, 34))

    def draw(self, mouse: Point) -> None:
        """Paint the dropdown last so it covers the network."""
        if self.size != self.screen.get_size():
            self.resize()
        width, height = self.size
        self.screen.fill(BACKGROUND)
        pg.draw.rect(self.screen, PANEL, (0, 0, width, 68))
        footer = pg.Rect(0, 0, width, self.footer_height)
        footer.bottom = height
        pg.draw.rect(self.screen, PANEL, footer)
        if self.graph:
            self.draw_network(self.graph, mouse)
        else:
            self.text(self.message, self.screen.get_rect().center,
                      MUTED, centered=True)
        self.text("FLY-IN", (26, 34), ACCENT)
        pg.draw.rect(self.screen, BACKGROUND, self.button, border_radius=7)
        pg.draw.rect(self.screen, ACCENT, self.button, 1, border_radius=7)
        fill = ACCENT if self.graph else "#43546a"
        if self.graph and self.sim_button.collidepoint(mouse):
            fill = "#94f6e5"
        pg.draw.rect(self.screen, fill, self.sim_button, border_radius=7)
        label = "SHOW SIMULATION"
        if self.playing:
            label = "PAUSE"
        elif self.simulation and self.simulation.finished:
            label = "REPLAY"
        elif self.simulation and self.simulation.turn:
            label = "RESUME"
        self.text(label, self.sim_button.center,
                  BACKGROUND if self.graph else MUTED, centered=True)
        clip = self.button.inflate(-24, 0)
        clip.width = max(0, clip.width - 25)
        self.screen.set_clip(clip)
        self.text(self.title, (145, 34))
        self.screen.set_clip(None)
        x = self.button.right - 23
        pg.draw.polygon(self.screen, ACCENT,
                        [(x - 7, 31), (x + 7, 31), (x, 38)])
        if self.open:
            row = self.button.copy()
            row.width = self.menu_right - row.left
            row.top = self.button.bottom
            row.height = self.row_height
            for path in self.files[self.offset:self.offset + self.limit]:
                fill = "#295068" if row.collidepoint(mouse) else PANEL
                pg.draw.rect(self.screen, fill, row)
                self.screen.set_clip(row)
                self.text(self.label(path), (145, row.centery))
                self.screen.set_clip(None)
                row.y += row.height

    def click(self, pos: Point) -> None:
        """Toggle the menu, select a row or dismiss on an outside click."""
        if self.sim_button.collidepoint(pos):
            self.open = False
            if self.graph is None:
                return
            if self.on_simulate:
                self.on_simulate(self.graph)
            elif self.simulation:
                if self.simulation.finished:
                    self.simulation.reset()
                    self.occupancy = self.simulation.occupancy
                self.playing = not self.playing
                self.next_turn = pg.time.get_ticks()
        elif self.button.collidepoint(pos):
            self.open = not self.open
        elif self.open:
            self.open = False
            row = (pos[1] - self.button.bottom) // self.row_height
            if (self.button.left <= pos[0] < self.menu_right
                    and 0 <= row < self.limit
                    and self.offset + row < len(self.files)):
                self.select(self.files[self.offset + row])

    def update(self, now: int) -> None:
        """Advance playback without blocking input or window resizing."""
        if self.playing and self.simulation and now >= self.next_turn:
            print(self.simulation.run(), flush=True)
            self.occupancy = self.simulation.occupancy
            self.playing = not self.simulation.finished
            self.next_turn = now + 1000

    def run(self, path: Path | None, graph: NetworkGraph | None) -> None:
        """Keep the map selector available throughout the preview."""
        if path:
            self.select(path, graph)
        clock = pg.time.Clock()
        while True:
            for event in pg.event.get():
                if event.type == pg.QUIT:
                    return
                if event.type == pg.KEYDOWN and event.key == pg.K_ESCAPE:
                    if not self.open:
                        return
                    self.open = False
                if event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
                    self.click(event.pos)
                if event.type == pg.MOUSEWHEEL and self.open:
                    self.offset = max(0, min(len(self.files) - self.limit,
                                             self.offset - event.y))
            self.update(pg.time.get_ticks())
            self.draw(pg.mouse.get_pos())
            pg.display.flip()
            clock.tick(30)
