"""Find the nearest fresh water using the bundled Gateway water raster."""

from __future__ import annotations

import logging
import math
from collections.abc import Iterable
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage

from core.coordinate_transform import MapCalibration

LOGGER = logging.getLogger(__name__)

# About 11 m per cell on the Gateway raster; thin rivers survive the averaging.
CELL_PIXELS = 8
MIN_ALPHA = 16
# Named water further than this from the raster (cave pools) is added as-is.
UNMAPPED_WATER_DISTANCE = 15_000.0


class WaterMap:
    """World positions of every water cell in the (inland only) water raster."""

    def __init__(self, points: list[tuple[float, float]]) -> None:
        self.points = points

    @classmethod
    def from_raster(
        cls,
        path: Path,
        calibration: MapCalibration,
        named_water: Iterable[tuple[float, float]] = (),
    ) -> "WaterMap | None":
        image = QImage(str(path))
        if image.isNull():
            LOGGER.error("Map data loading error: unreadable water raster %s", path)
            return None
        width = max(1, image.width() // CELL_PIXELS)
        height = max(1, image.height() // CELL_PIXELS)
        scale_x = image.width() / width
        scale_y = image.height() / height
        alpha = image.scaled(
            width,
            height,
            Qt.AspectRatioMode.IgnoreAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        ).convertToFormat(QImage.Format.Format_Alpha8)
        data = bytes(alpha.constBits())
        stride = alpha.bytesPerLine()
        points = []
        for row in range(height):
            line = data[row * stride : row * stride + width]
            for column, value in enumerate(line):
                if value > MIN_ALPHA:
                    points.append(
                        calibration.pixel_to_world(
                            (column + 0.5) * scale_x, (row + 0.5) * scale_y
                        )
                    )
        water = cls(points)
        for x, y in named_water:
            nearest = water.nearest(x, y)
            if nearest is None or nearest[2] > UNMAPPED_WATER_DISTANCE:
                water.points.append((x, y))
        return water

    def nearest(self, x: float, y: float) -> tuple[float, float, float] | None:
        if not self.points:
            return None
        best = min(self.points, key=lambda point: (point[0] - x) ** 2 + (point[1] - y) ** 2)
        return best[0], best[1], math.hypot(best[0] - x, best[1] - y)
