from datetime import datetime, timezone

import pytest

from core.models import Position
from core.navigation import (
    cardinal_direction,
    format_fix_age,
    heading_degrees,
    nearest_named_poi,
    nearest_point_target,
    nearest_zone_target,
    planar_distance,
)


def position(x, y, z=0):
    return Position(x, y, z, datetime.now(timezone.utc))


@pytest.mark.parametrize(
    ("target", "heading", "direction"),
    [
        ((0, 10), 0, "N"),
        ((10, 0), 90, "E"),
        ((0, -10), 180, "S"),
        ((-10, 0), 270, "W"),
        ((10, 10), 45, "NE"),
    ],
)
def test_heading(target, heading, direction):
    result = heading_degrees(position(0, 0), position(*target))
    assert result == pytest.approx(heading)
    assert cardinal_direction(result) == direction


def test_planar_distance_ignores_altitude():
    assert planar_distance(position(0, 0, 500), position(300, 400, 900)) == 500


def test_nearest_named_poi_uses_only_visible_intentionally_labeled_points():
    layers = {
        "locations": [
            {"name": "Hidden landmark", "position": [1, 0]},
            {"name": "Visible landmark", "position": [300, 400]},
            {"name": "Malformed", "position": ["not-a-number", 0]},
        ],
        "water": [
            {"name": "Unlabeled pond", "position": [2, 0], "show_label": False},
            {"name": "North pond", "position": [0, 1000]},
        ],
        "ai": [{"name": "Boar 1", "position": [3, 0], "show_label": False}],
    }
    result = nearest_named_poi(
        position(0, 0),
        layers,
        {"locations": False, "water": True, "ai": True},
    )

    assert result is not None
    assert result.name == "North pond"
    assert result.layer == "water"
    assert result.distance == 1000
    assert result.heading == 0


def test_nearest_named_poi_ties_are_deterministic_and_invalid_records_are_safe():
    layers = {
        "water": [
            {"name": "First", "position": [100, 0]},
            {"name": "Second", "position": [-100, 0]},
            {"name": "", "position": [0, 0]},
            {"position": [0, 0]},
            {"name": "Infinite", "position": [float("inf"), 0]},
        ]
    }

    result = nearest_named_poi(position(0, 0), layers, {"water": True})

    assert result is not None
    assert result.name == "First"
    assert result.heading == 90
    assert nearest_named_poi(position(0, 0), layers, {"water": False}) is None


SQUARE = [[0, 0], [100, 0], [100, 100], [0, 100]]


def test_nearest_zone_is_its_closest_edge_and_zero_inside():
    zones = [{"name": "Square", "polygon": SQUARE}]
    outside = nearest_zone_target(position(150, 50), zones, {}, "Zone")
    assert (outside.name, outside.x, outside.y) == ("Square", 100, 50)
    assert outside.distance == pytest.approx(50)
    assert nearest_zone_target(position(50, 50), zones, {}, "Zone").distance == 0


def test_nearest_zone_supports_circles_and_skips_hidden_zones():
    zones = [
        {"name": "Near", "polygon": SQUARE},
        {"name": "Circle", "position": [1000, 0], "radius": 100},
    ]
    found = nearest_zone_target(position(1300, 0), zones, {}, "Zone")
    assert (found.name, found.x, found.y, found.distance) == ("Circle", 1100, 0, 200)
    found = nearest_zone_target(position(150, 0), zones, {"Near": False}, "Zone")
    assert found.name == "Circle"


def test_nearest_point_skips_malformed_records_and_names_unnamed_ones():
    items = [{"position": "bad"}, {"position": [30, 40]}, {"name": "Far", "position": [500, 0]}]
    found = nearest_point_target(position(0, 0), items, "Salt lick")
    assert (found.name, found.distance) == ("Salt lick", 50)
    assert nearest_point_target(position(0, 0), [], "Salt lick") is None


@pytest.mark.parametrize(
    ("seconds", "text"),
    [(30, "30 s ago"), (59, "50 s ago"), (60, "1 min ago"), (3599, "59 min ago"), (7200, "2 h ago")],
)
def test_fix_age_text(seconds, text):
    assert format_fix_age(seconds) == text
