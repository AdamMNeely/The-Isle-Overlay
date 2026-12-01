"""Where the player travels most, as distance walked per map cell."""

from __future__ import annotations

import json
import logging
import math
from pathlib import Path

LOGGER = logging.getLogger(__name__)

FORMAT_VERSION = 1
# 150 m cells: a few metres to either side of a path still lands in one cell.
CELL_SIZE = 15_000.0
# Same generous speed bound as Automatic Tracking; faster moves are respawns.
MAX_TRAVEL_SPEED = 2_000.0
JUMP_ALLOWANCE = 5_000.0
# Fixes further apart than this are too sparse to guess the path between.
MAX_SEGMENT = 200_000.0


class TravelHeatmap:
    """Accumulate the distance travelled through each grid cell.

    Heat follows the line between consecutive fixes, so it shows where the
    player went rather than where coordinates happened to be read.
    """

    def __init__(self, cells: dict[tuple[int, int], float] | None = None) -> None:
        self.cells: dict[tuple[int, int], float] = dict(cells or {})
        self.dirty = False

    @staticmethod
    def cell_of(x: float, y: float) -> tuple[int, int]:
        return math.floor(x / CELL_SIZE), math.floor(y / CELL_SIZE)

    @property
    def maximum(self) -> float:
        return max(self.cells.values(), default=0.0)

    def add_segment(
        self, start: tuple[float, float], end: tuple[float, float], elapsed: float
    ) -> bool:
        """Add one move; returns False for respawns and too-sparse fixes."""

        length = math.hypot(end[0] - start[0], end[1] - start[1])
        if length <= 0.0 or length > MAX_SEGMENT:
            return False
        if length > JUMP_ALLOWANCE + MAX_TRAVEL_SPEED * max(0.0, elapsed):
            return False
        steps = max(1, math.ceil(length / (CELL_SIZE / 4)))
        share = length / steps
        for step in range(steps):
            t = (step + 0.5) / steps
            cell = self.cell_of(
                start[0] + (end[0] - start[0]) * t, start[1] + (end[1] - start[1]) * t
            )
            self.cells[cell] = self.cells.get(cell, 0.0) + share
        self.dirty = True
        return True

    def clear(self) -> None:
        self.cells.clear()
        self.dirty = True

    def to_dict(self) -> dict[str, object]:
        return {
            "format_version": FORMAT_VERSION,
            "cell_size": CELL_SIZE,
            "cells": [[x, y, round(value, 1)] for (x, y), value in sorted(self.cells.items())],
        }

    @classmethod
    def load(cls, path: Path) -> "TravelHeatmap":
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return cls()
        except (OSError, json.JSONDecodeError) as exc:
            LOGGER.error("Travel heat map could not be read: %s", exc)
            return cls()
        if not isinstance(value, dict) or value.get("cell_size") != CELL_SIZE:
            LOGGER.warning("Travel heat map has an unknown format; starting a new one")
            return cls()
        cells: dict[tuple[int, int], float] = {}
        for entry in value.get("cells", []):
            try:
                x, y, amount = int(entry[0]), int(entry[1]), float(entry[2])
            except (TypeError, ValueError, IndexError):
                continue
            if math.isfinite(amount) and amount > 0.0:
                cells[(x, y)] = amount
        return cls(cells)

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + ".tmp")
        temporary.write_text(json.dumps(self.to_dict()) + "\n", encoding="utf-8")
        temporary.replace(path)
        self.dirty = False
