"""In-memory application state shared by the full map and mini map."""

from __future__ import annotations

import time
from collections import deque
from typing import Any

from PySide6.QtCore import QObject, Signal

from core.models import Position, Waypoint
from core.navigation import heading_degrees, planar_distance
from core.travel_heatmap import TravelHeatmap


class AppState(QObject):
    # A position older than this is shown as possibly out of date.
    STALE_AFTER_S = 30.0

    position_changed = Signal(object, object)
    position_confirmed = Signal()
    heatmap_changed = Signal()
    species_changed = Signal()
    breadcrumbs_changed = Signal()
    waypoint_changed = Signal(object)
    layers_changed = Signal()
    settings_changed = Signal()

    def __init__(self, settings: dict[str, Any]) -> None:
        super().__init__()
        self.settings = settings
        self.current_position: Position | None = None
        self.previous_position: Position | None = None
        self.breadcrumbs: deque[Position] = deque(
            maxlen=int(settings["breadcrumb_max_points"])
        )
        self.active_waypoint: Waypoint | None = None
        self.last_movement_heading: float | None = None
        self.last_movement_distance: float = 0.0
        self.last_fix_at: float | None = None
        self.heatmap = TravelHeatmap()
        self.current_species: str | None = settings.get("current_species") or None

    def update_position(self, position: Position) -> None:
        if self.current_position is not None:
            if (
                position.x == self.current_position.x
                and position.y == self.current_position.y
                and position.z == self.current_position.z
            ):
                self.confirm_position()
                return
            self.previous_position = self.current_position
            if self.last_fix_at is not None and self.heatmap.add_segment(
                (self.previous_position.x, self.previous_position.y),
                (position.x, position.y),
                time.monotonic() - self.last_fix_at,
            ):
                self.heatmap_changed.emit()
            self.last_movement_heading = heading_degrees(self.previous_position, position)
            self.last_movement_distance = planar_distance(self.previous_position, position)
        self.current_position = position
        self.last_fix_at = time.monotonic()
        if self.settings["breadcrumbs_enabled"]:
            self.breadcrumbs.append(position)
            self.breadcrumbs_changed.emit()
        self.position_changed.emit(self.current_position, self.previous_position)

    def confirm_position(self) -> None:
        """Record a fresh read of the unchanged current position."""

        if self.current_position is None:
            return
        self.last_fix_at = time.monotonic()
        self.position_confirmed.emit()

    def fix_age(self, now: float | None = None) -> float | None:
        if self.last_fix_at is None:
            return None
        return max(0.0, (time.monotonic() if now is None else now) - self.last_fix_at)

    def set_species(self, name: str | None) -> None:
        name = name or None
        if name == self.current_species:
            return
        self.current_species = name
        self.settings["current_species"] = name or ""
        self.species_changed.emit()

    def clear_heatmap(self) -> None:
        self.heatmap.clear()
        self.heatmap_changed.emit()

    def set_waypoint(self, waypoint: Waypoint | None) -> None:
        self.active_waypoint = waypoint
        self.waypoint_changed.emit(waypoint)

    def clear_breadcrumbs(self) -> None:
        self.breadcrumbs.clear()
        self.breadcrumbs_changed.emit()

    def apply_breadcrumb_limit(self, maximum: int) -> None:
        existing = list(self.breadcrumbs)[-maximum:]
        self.breadcrumbs = deque(existing, maxlen=maximum)
        self.breadcrumbs_changed.emit()

