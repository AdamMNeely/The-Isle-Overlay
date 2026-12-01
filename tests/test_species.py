import json
from pathlib import Path

import pytest

from core.species import food_locations, load_species_foods, parse_skin_code

ROOT = Path(__file__).resolve().parents[1]


def test_bundled_food_lists_load_in_game_order(tmp_path):
    foods = load_species_foods(ROOT / "data" / "species.json")
    assert {"Austroraptor", "Beipiaosaurus", "Tenontosaurus", "Tyrannosaurus"} <= set(foods)
    assert foods["Austroraptor"][:4] == ["crab", "schooling fish", "clam", "bullfrog"]
    assert foods["Austroraptor"][-1] == "sea turtle"  # below the screenshot's scroll
    assert load_species_foods(tmp_path / "missing.json") == {}


@pytest.mark.parametrize(
    ("text", "species"),
    [
        ("Beipiaosaurus010363636FF352A2AFFA7A697FF51515AFF70707EFFF2BE55FF", "Beipiaosaurus"),
        (" Austroraptor01AABBCCDD\n", "Austroraptor"),
        ("Beipiaosaurus", None),
        ("88,879.526, 288,696.110, 21,112.882", None),
        ("Ab01AABBCCDD", None),
        ("Hello world", None),
    ],
)
def test_skin_code_names_the_species(text, species):
    assert parse_skin_code(text) == species


def test_preferred_foods_map_to_bundled_points_and_players_do_not():
    layers = {
        name: json.loads((ROOT / "data" / f"{name}.json").read_text(encoding="utf-8"))["items"]
        for name in ("ai", "food")
    }
    assert food_locations("crab", layers) and food_locations("horned melon", layers)
    assert all(item["name"].startswith("Clam Rock") for item in food_locations("clam", layers))
    assert food_locations("hypsilophodon", layers) == []
    assert food_locations("sanctuary mushroom", layers) == []
