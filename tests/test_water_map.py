import json
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtGui import QGuiApplication

from core.coordinate_transform import load_calibration
from core.water_map import WaterMap

ROOT = Path(__file__).resolve().parents[1]


def test_every_named_water_is_findable_including_cave_pools():
    app = QGuiApplication.instance() or QGuiApplication([])
    calibration = load_calibration(ROOT / "assets" / "map" / "calibration.json")
    labels = json.loads((ROOT / "data" / "water.json").read_text(encoding="utf-8"))["items"]
    named = [tuple(item["position"]) for item in labels]
    raster_only = WaterMap.from_raster(ROOT / "assets" / "map" / "gateway_water.webp", calibration)
    cave = next(tuple(i["position"]) for i in labels if i["name"] == "Volcano Cave")
    assert raster_only.nearest(*cave)[2] > 15_000  # cave water is not on the raster
    water = WaterMap.from_raster(
        ROOT / "assets" / "map" / "gateway_water.webp", calibration, named
    )
    assert len(water.points) == len(raster_only.points) + 2  # the two cave pools
    for item in labels:
        x, y = item["position"]
        assert water.nearest(x, y)[2] < 15_000, item["name"]  # within 150 m
    del app


def test_missing_raster_or_no_water_finds_nothing(tmp_path):
    app = QGuiApplication.instance() or QGuiApplication([])
    calibration = load_calibration(ROOT / "assets" / "map" / "calibration.json")
    assert WaterMap.from_raster(tmp_path / "missing.webp", calibration) is None
    assert WaterMap([]).nearest(0, 0) is None
    del app
