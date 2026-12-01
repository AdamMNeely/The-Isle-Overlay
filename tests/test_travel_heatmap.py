import json

import pytest

from core.travel_heatmap import CELL_SIZE, TravelHeatmap


def test_heat_follows_the_path_between_fixes_weighted_by_distance():
    heatmap = TravelHeatmap()
    assert heatmap.add_segment((0, 1000), (4 * CELL_SIZE, 1000), elapsed=60)
    assert set(heatmap.cells) == {(0, 0), (1, 0), (2, 0), (3, 0)}
    assert sum(heatmap.cells.values()) == pytest.approx(4 * CELL_SIZE)
    assert heatmap.cells[(1, 0)] == pytest.approx(CELL_SIZE)


def test_small_sideways_wobble_stays_in_the_same_cells():
    heatmap = TravelHeatmap()
    heatmap.add_segment((1000, 1000), (CELL_SIZE - 1000, 1000), elapsed=30)
    heatmap.add_segment((1000, 1300), (CELL_SIZE - 1000, 1200), elapsed=30)
    assert list(heatmap.cells) == [(0, 0)]


@pytest.mark.parametrize(
    ("end", "elapsed"),
    [
        ((0, 0), 10),  # no movement
        ((200_000, 0), 1),  # respawn: faster than any dinosaur
        ((300_000, 0), 600),  # fixes too far apart to guess the path
    ],
)
def test_respawns_idle_reads_and_sparse_fixes_add_no_heat(end, elapsed):
    heatmap = TravelHeatmap()
    assert not heatmap.add_segment((0, 0), end, elapsed)
    assert heatmap.cells == {} and not heatmap.dirty


def test_save_and_load_round_trip_and_reject_bad_files(tmp_path):
    path = tmp_path / "travel_heatmap.json"
    heatmap = TravelHeatmap()
    heatmap.add_segment((0, 0), (-2 * CELL_SIZE, 0), elapsed=60)
    heatmap.save(path)
    assert not heatmap.dirty
    assert TravelHeatmap.load(path).cells == pytest.approx(heatmap.cells)

    assert TravelHeatmap.load(tmp_path / "missing.json").cells == {}
    path.write_text("{not json", encoding="utf-8")
    assert TravelHeatmap.load(path).cells == {}
    path.write_text(json.dumps({"cell_size": 1, "cells": [[0, 0, 5]]}), encoding="utf-8")
    assert TravelHeatmap.load(path).cells == {}
    path.write_text(
        json.dumps({"cell_size": CELL_SIZE, "cells": [[0, 0, 5], ["x", 0, 1], [1, 1, -3]]}),
        encoding="utf-8",
    )
    assert TravelHeatmap.load(path).cells == {(0, 0): 5.0}
