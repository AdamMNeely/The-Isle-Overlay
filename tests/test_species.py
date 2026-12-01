import json
from pathlib import Path

import pytest

from core.species import (
    SpeciesBook,
    food_locations,
    parse_food_list,
    parse_skin_code,
)

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures"


def _ocr(name):
    # Real Tesseract output for the Preferred Food list on full Tab screenshots.
    return (FIXTURES / f"food_list_{name}.txt").read_text(encoding="utf-8")


def _book(tmp_path):
    return SpeciesBook.load(ROOT / "data" / "species.json", tmp_path / "species.json")


def test_food_names_are_read_without_the_misread_tier_symbols():
    assert parse_food_list(_ocr("austro"))[:4] == ["crab", "schooling fish", "clam", "bullfrog"]
    assert parse_food_list(_ocr("teno"))[-1] == "violet apollan k-trifolium"
    assert len(parse_food_list(_ocr("beipy"))) == 11
    assert parse_food_list("Preferred Food:\nnothing here") == []


@pytest.mark.parametrize(
    ("name", "species"),
    [("austro", "Austroraptor"), ("teno", "Tenontosaurus"), ("beipy", "Beipiaosaurus")],
)
def test_bundled_species_are_identified_from_full_and_scrolled_lists(tmp_path, name, species):
    book = _book(tmp_path)
    foods = parse_food_list(_ocr(name))
    assert book.identify(foods) == species
    assert book.identify(foods[-5:]) == species  # only part of the list visible


def test_unknown_or_too_short_lists_are_not_guessed(tmp_path):
    book = _book(tmp_path)
    assert book.identify(["crab", "schooling fish"]) is None
    assert book.identify(["agave", "sumac", "coconut", "papaya"]) is None


def test_bundled_carnivore_lists_come_from_game_data(tmp_path):
    book = _book(tmp_path)
    assert book.species["Austroraptor"][-1] == "sea turtle"  # below the screenshot's scroll
    # Allosaurus's whole list is also on Tyrannosaurus's; the order tells them apart.
    for name in ("Allosaurus", "Tyrannosaurus", "Pteranodon", "Troodon"):
        known = book.species[name]
        assert book.identify(known) == name
        assert book.identify(known[3:8]) == name  # scrolled
        assert book.identify(known[:3] + known[4:7]) == name  # one line not read


def test_learned_species_are_saved_and_extended(tmp_path):
    book = _book(tmp_path)
    book.learn("Stegosaurus", ["fiddlehead", "ash", "sumac"])
    book.learn("Stegosaurus", ["sumac", "trillium", "mango"])
    reloaded = _book(tmp_path)
    assert reloaded.species["Stegosaurus"] == ["fiddlehead", "ash", "sumac", "trillium", "mango"]
    assert reloaded.identify(["fiddlehead", "sumac", "trillium"]) == "Stegosaurus"
    saved = json.loads((tmp_path / "species.json").read_text(encoding="utf-8"))
    assert set(saved["species"]) == {"Stegosaurus"}  # bundled entries are not copied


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
