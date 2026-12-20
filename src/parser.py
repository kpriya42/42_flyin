"""
Parse Fly-in text maps.
"""

from pathlib import Path
from pydantic import ValidationError
from model import Connection, NetworkGraph, Zone


class ParseError(Exception):
    """Raised when the map file contains invalid syntax or values."""

    def __init__(self, line_number: int, message: str) -> None:
        """Store the line number and build a readable message.

        Args:
            line_number: Line in the map file where the error occurred.
            message: Description of what is wrong.
        """
        self.line_number = line_number
        self.message = message
        super().__init__(f"Line {line_number}: {message}")


class ConfigParser:
    """Read a Fly-in map and report errors at their source lines."""

    def __init__(self, path: str | Path) -> None:
        """Store the map path for subsequent reads."""
        self.path = Path(path)

    @staticmethod
    def _integer(value: str, field: str) -> int:
        """Read a signed decimal integer without accepting floats."""
        digits = value
        if value.startswith(("+", "-")):
            digits = value[1:]
        if not digits.isascii() or not digits.isdigit():
            raise ValueError(f"{field} must be an integer")
        return int(value)

    @staticmethod
    def _metadata(block: str, allowed: set[str]) -> dict[str, str]:
        """Read one optional bracketed list of unique key-value pairs."""
        if not block:
            return {}
        if not block.startswith("[") or not block.endswith("]"):
            raise ValueError("expected metadata like [key=value]")

        content = block[1:-1].strip()
        if not content or "[" in content or "]" in content:
            raise ValueError("expected a single non-empty metadata block")

        fields: dict[str, str] = {}
        for item in content.split():
            # Partition the string into three parts
            # using the given separator '='
            key, _, value = item.partition("=")
            if not value or "=" in value:
                raise ValueError(f"invalid metadata entry {item!r}")
            if key not in allowed:
                raise ValueError(f"unknown metadata key {key!r}")
            if key in fields:
                raise ValueError(f"duplicate metadata key {key!r}")
            fields[key] = value
        return fields

    def _hub(self, body: str, endpoint: bool) -> Zone:
        """
        Parse coordinates and tags, ignoring endpoint capacity.
        argument endpoint is a boolean indicating whether the hub
        is a start_hub or end_hub
        """
        parts = body.split(maxsplit=3)
        if len(parts) < 3:
            raise ValueError("expected name x y [metadata]")

        name, x, y = parts[:3]
        if len(parts) == 4:
            metadata = parts[3]
        else:
            metadata = ""  # no metadata provided
        allowed_keys = {"zone", "color", "max_drones"}
        tags = self._metadata(metadata, allowed_keys)

        if endpoint:
            max_drones = None
        else:
            value = tags.get("max_drones", "1")
            max_drones = self._integer(value, "max_drones")

        return Zone.model_validate({
            "name": name,
            "x": self._integer(x, "x"),
            "y": self._integer(y, "y"),
            "zone_type": tags.get("zone", "normal"),
            "color": tags.get("color"),
            "max_drones": max_drones})

    def _connection(self, body: str, hubs: dict[str, Zone]) -> Connection:
        """Resolve a link against hubs already read."""
        parts = body.split(maxsplit=1)
        if not parts or parts[0].count("-") != 1:
            raise ValueError("expected connection: name1-name2 [metadata]")
        first, second = parts[0].split("-")
        for name in (first, second):
            if name not in hubs:
                raise ValueError(f"undefined hub {name!r}")
        if first == second:
            raise ValueError(f"hub {first!r} cannot connect to itself")
        tags = self._metadata(parts[1] if len(parts) == 2 else "",
                              {"max_link_capacity"})
        return Connection(
            zone_first=first, zone_next=second,
            max_link_capacity=self._integer(
                tags.get("max_link_capacity", "1"), "max_link_capacity"))

    def parsetxt(self) -> NetworkGraph:
        """Return a graph or raise ParseError at the first bad line."""
        count: int | None = None
        hubs: dict[str, Zone] = {}
        seenhubs: dict[str, str] = {}
        connections: list[Connection] = []
        seenconnections: set[frozenset[str]] = set()
        number = 0

        with self.path.open(encoding="utf-8") as file:
            for number, raw in enumerate(file, 1):
                line = raw.strip()
                if not line or line.startswith("#"):
                    continue
                ltype, separator, body = line.partition(":")
                body = body.strip()
                try:
                    if not separator:
                        raise ValueError("missing ':' after directive")

                    if count is None:
                        if ltype != "nb_drones":
                            raise ValueError("expected nb_drones first")
                        count = self._integer(body, ltype)
                        if count <= 0:
                            raise ValueError("nb_drones must be positive")

                    elif ltype in ("hub", "start_hub", "end_hub"):
                        if ltype in seenhubs:
                            raise ValueError(f"duplicate {ltype}")
                        hub = self._hub(body, ltype != "hub")
                        if hub.name in hubs:
                            # !r - hub.name is shown within ''
                            raise ValueError(f"duplicate hub {hub.name!r}")
                        hubs[hub.name] = hub
                        if ltype != "hub":
                            seenhubs[ltype] = hub.name

                    elif ltype == "connection":
                        link = self._connection(body, hubs)
                        pair = frozenset((link.zone_first, link.zone_next))
                        if pair in seenconnections:
                            raise ValueError(f"duplicate connection {body}")
                        seenconnections.add(pair)
                        connections.append(link)

                    elif ltype == "nb_drones":
                        raise ValueError("duplicate nb_drones")
                    else:
                        raise ValueError(f"unknown directive {ltype!r}")
                except ValidationError as error:
                    issue = error.errors()[0]
                    message = f"{issue['loc'][0]}: {issue['msg']}"
                    raise ParseError(number, message) from error
                except ValueError as error:
                    raise ParseError(number, str(error)) from error

        if count is None:
            raise ParseError(number + 1, "missing nb_drones")
        for ltype in ("start_hub", "end_hub"):
            if ltype not in seenhubs:
                raise ParseError(number + 1, f"missing {ltype}")

        return NetworkGraph(
            nb_drones=count,
            start_hub=seenhubs["start_hub"],
            end_hub=seenhubs["end_hub"],
            hubs=hubs,
            connections=connections)
