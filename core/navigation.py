"""Pure navigation calculations independent from the UI."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

from core.models import Position, Waypoint


CARDINAL_DIRECTIONS = (
    "N",
    "NNE",
    "NE",
    "ENE",
    "E",
    "ESE",
    "SE",
    "SSE",
    "S",
    "SSW",
    "SW",
    "WSW",
    "W",
    "WNW",
    "NW",
    "NNW",
)

NAMED_POI_LAYERS = (
    "water",
    "locations",
    "food",
    "ai",
    "gastrolith",
    "salt_licks",
    "spawns",
    "custom_markers",
)


@dataclass(frozen=True, slots=True)
class NearestPoi:
    """The closest eligible named point in the editable local map data."""

    name: str
    layer: str
    x: float
    y: float
    distance: float
    heading: float | None


def planar_distance(a: Position | Waypoint, b: Position | Waypoint) -> float:
    """Return two-dimensional world distance between two points."""

    return math.hypot(b.x - a.x, b.y - a.y)


def spatial_distance(a: Position | Waypoint, b: Position | Waypoint) -> float:
    """Return three-dimensional world distance between two points."""

    return math.sqrt((b.x - a.x) ** 2 + (b.y - a.y) ** 2 + (b.z - a.z) ** 2)


def heading_degrees(a: Position | Waypoint, b: Position | Waypoint) -> float | None:
    """Return compass heading where north is +Y and east is +X."""

    dx = b.x - a.x
    dy = b.y - a.y
    if math.isclose(dx, 0.0, abs_tol=1e-9) and math.isclose(dy, 0.0, abs_tol=1e-9):
        return None
    return math.degrees(math.atan2(dx, dy)) % 360.0


def cardinal_direction(heading: float | None) -> str:
    if heading is None:
        return "—"
    index = int((heading + 11.25) // 22.5) % 16
    return CARDINAL_DIRECTIONS[index]


def format_distance(world_units: float) -> str:
    """Format Unreal centimetres as metres/kilometres.

    The Isle uses Unreal world units, conventionally centimetres. Calibration
    can still be changed independently of this display convention.
    """

    metres = world_units / 100.0
    return f"{metres / 1000.0:.2f} km" if metres >= 1000.0 else f"{metres:.0f} m"


def nearest_named_poi(
    player: Position,
    layers: Mapping[str, Sequence[Mapping[str, Any]]],
    enabled_layers: Mapping[str, Any],
) -> NearestPoi | None:
    """Find the nearest visible point that is intended to have a name label.

    Editable data can contain placeholder or malformed records. They are skipped
    here just as they are by the renderer. Layer order followed by source order
    provides deterministic tie-breaking.
    """

    nearest: NearestPoi | None = None
    for layer_name in NAMED_POI_LAYERS:
        if not bool(enabled_layers.get(layer_name, True)):
            continue
        for item in layers.get(layer_name, ()):
            if item.get("show_label", True) is False:
                continue
            name_value = item.get("name")
            if not isinstance(name_value, str) or not name_value.strip():
                continue
            try:
                item_position = item["position"]
                x = float(item_position[0])
                y = float(item_position[1])
            except (KeyError, TypeError, ValueError, IndexError):
                continue
            if not math.isfinite(x) or not math.isfinite(y):
                continue
            dx = x - player.x
            dy = y - player.y
            distance = math.hypot(dx, dy)
            if nearest is not None and distance >= nearest.distance:
                continue
            heading = None
            if not (
                math.isclose(dx, 0.0, abs_tol=1e-9)
                and math.isclose(dy, 0.0, abs_tol=1e-9)
            ):
                heading = math.degrees(math.atan2(dx, dy)) % 360.0
            nearest = NearestPoi(
                name=name_value.strip(),
                layer=layer_name,
                x=x,
                y=y,
                distance=distance,
                heading=heading,
            )
    return nearest


@dataclass(frozen=True, slots=True)
class NearestTarget:
    """The closest point of a destination; distance 0 means already there."""

    name: str
    x: float
    y: float
    distance: float


def format_fix_age(seconds: float) -> str:
    if seconds < 60.0:
        return f"{int(seconds) // 10 * 10} s ago"
    minutes = int(seconds // 60)
    return f"{minutes} min ago" if minutes < 60 else f"{minutes // 60} h ago"


def _world_point(value: Any) -> tuple[float, float] | None:
    try:
        x, y = float(value[0]), float(value[1])
    except (TypeError, ValueError, IndexError):
        return None
    return (x, y) if math.isfinite(x) and math.isfinite(y) else None


def nearest_point_target(
    player: Position, items: Sequence[Mapping[str, Any]], default_name: str
) -> NearestTarget | None:
    nearest: NearestTarget | None = None
    for item in items:
        point = _world_point(item.get("position"))
        if point is None:
            continue
        distance = math.hypot(point[0] - player.x, point[1] - player.y)
        if nearest is None or distance < nearest.distance:
            name = item.get("name")
            label = name.strip() if isinstance(name, str) and name.strip() else default_name
            nearest = NearestTarget(label, point[0], point[1], distance)
    return nearest


def _closest_on_segment(
    px: float, py: float, a: tuple[float, float], b: tuple[float, float]
) -> tuple[float, float]:
    dx, dy = b[0] - a[0], b[1] - a[1]
    length_squared = dx * dx + dy * dy
    if length_squared == 0.0:
        return a
    t = max(0.0, min(1.0, ((px - a[0]) * dx + (py - a[1]) * dy) / length_squared))
    return a[0] + t * dx, a[1] + t * dy


def _inside_polygon(px: float, py: float, polygon: Sequence[tuple[float, float]]) -> bool:
    inside = False
    previous = polygon[-1]
    for current in polygon:
        if (current[1] > py) != (previous[1] > py):
            crossing = previous[0] + (py - previous[1]) * (current[0] - previous[0]) / (
                current[1] - previous[1]
            )
            if px < crossing:
                inside = not inside
        previous = current
    return inside


def _closest_in_zone(
    player: Position, zone: Mapping[str, Any]
) -> tuple[float, float, float] | None:
    """Return the zone's closest point to the player and its distance."""

    if "polygon" in zone:
        raw = zone.get("polygon")
        polygon = [_world_point(point) for point in raw] if isinstance(raw, list) else []
        if len(polygon) < 3 or any(point is None for point in polygon):
            return None
        points: list[tuple[float, float]] = polygon  # type: ignore[assignment]
        if _inside_polygon(player.x, player.y, points):
            return player.x, player.y, 0.0
        best: tuple[float, float, float] | None = None
        for index, start in enumerate(points):
            x, y = _closest_on_segment(
                player.x, player.y, start, points[(index + 1) % len(points)]
            )
            distance = math.hypot(x - player.x, y - player.y)
            if best is None or distance < best[2]:
                best = (x, y, distance)
        return best
    centre = _world_point(zone.get("position"))
    try:
        radius = float(zone.get("radius", 0.0))
    except (TypeError, ValueError):
        return None
    if centre is None or radius <= 0.0:
        return None
    dx, dy = player.x - centre[0], player.y - centre[1]
    from_centre = math.hypot(dx, dy)
    if from_centre <= radius:
        return player.x, player.y, 0.0
    scale = radius / from_centre
    return centre[0] + dx * scale, centre[1] + dy * scale, from_centre - radius


def nearest_zone_target(
    player: Position,
    zones: Sequence[Mapping[str, Any]],
    individual: Mapping[str, Any],
    default_name: str,
) -> NearestTarget | None:
    """Find the closest edge of a zone, skipping zones the player has hidden."""

    nearest: NearestTarget | None = None
    for zone in zones:
        name = str(zone.get("name") or default_name)
        if individual.get(name, True) is False:
            continue
        closest = _closest_in_zone(player, zone)
        if closest is not None and (nearest is None or closest[2] < nearest.distance):
            nearest = NearestTarget(name, *closest)
    return nearest
