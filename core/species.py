"""Identify the player's dinosaur from the Tab screen's Preferred Food list."""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Any, Mapping, Sequence

LOGGER = logging.getLogger(__name__)

MIN_FOODS = 3
MATCH_SHARE = 0.75
MATCH_MARGIN = 0.25

# In-game food name -> (map layer, item name prefix in the bundled data).
FOOD_SOURCES = {
    "crab": ("ai", "Crab"),
    "schooling fish": ("ai", "Fish"),
    "elite fish": ("ai", "Fish"),
    "bullfrog": ("ai", "Frog"),
    "chicken": ("ai", "Chicken"),
    "rabbit": ("ai", "Rabbit"),
    "boar": ("ai", "Boar"),
    "deer": ("ai", "Deer"),
    "goat": ("ai", "Goat"),
    "turtle": ("ai", "Turtle"),
    "sea turtle": ("ai", "Turtle"),
    "deinosuchus": ("ai", "Deinosuchus AI"),
    "gallimimus": ("ai", "Gallimimus AI"),
    "clam": ("food", "Clam Rock"),
    "mountain ash": ("food", "Ash"),
    "wild potato root": ("food", "Potato"),
    "radish flower": ("food", "Radish"),
    "radish root": ("food", "Radish"),
    "fireweed": ("food", "Fireweed"),
    "horned melon": ("food", "Melon"),
    "variegated orange": ("food", "Orange"),
    "azure apollan k-trifolium": ("food", "Azure Apol"),
    "crimson apollan k-trifolium": ("food", "Crimson Apol"),
    "violet apollan k-trifolium": ("food", "Violet Apol"),
    **{
        name.lower(): ("food", name)
        for name in (
            "Agave",
            "Banana",
            "Cashew",
            "Chanterelle",
            "Coconut",
            "Fiddlehead",
            "Jackfruit",
            "Mango",
            "Marigold",
            "Papaya",
            "Pumpkin",
            "Red Currant",
            "Russula",
            "Sumac",
            "Sunchoke",
            "Trillium",
        )
    },
}

_LOCATED = re.compile(r",\s*\S*ocated", re.IGNORECASE)
# Tab screen "Skin Code" copy: species name, digits, then RRGGBBAA colours,
# e.g. Beipiaosaurus010363636FF352A2AFF...
_SKIN_CODE = re.compile(r"^(?P<name>[A-Z][A-Za-z]{3,}?)\d+(?:[0-9A-Fa-f]{8})+$")


def parse_skin_code(text: str) -> str | None:
    """Return the species named by a copied skin code, or None."""

    match = _SKIN_CODE.match(text.strip())
    return match.group("name") if match else None


def parse_food_list(text: str) -> list[str]:
    """Return food names in list order, lowercased, without the tier symbol.

    OCR reads the alpha/beta/gamma symbols as junk such as "QL", "B" or "'Y";
    they always come before the name, which starts with a real word.
    """

    foods: list[str] = []
    for line in text.splitlines():
        match = _LOCATED.search(line)
        if match is None:
            continue
        words = line[: match.start()].split()
        while words and (len(words[0]) <= 2 or not words[0].isalpha()):
            words.pop(0)
        name = " ".join(words).lower()
        if len(name) >= 3 and name not in foods:
            foods.append(name)
    return foods


class SpeciesBook:
    """Known food lists per species; learns new species and longer lists."""

    def __init__(
        self,
        species: Mapping[str, Sequence[str]] | None = None,
        learned_path: Path | None = None,
    ) -> None:
        self.species: dict[str, list[str]] = {
            name: list(foods) for name, foods in (species or {}).items()
        }
        self.learned_path = learned_path

    @classmethod
    def load(cls, bundled_path: Path, learned_path: Path) -> "SpeciesBook":
        book = cls(learned_path=learned_path)
        for path in (bundled_path, learned_path):
            for name, foods in _read_species(path).items():
                book._merge(name, foods)
        return book

    def identify(self, foods: Sequence[str]) -> str | None:
        """Name the species whose list shows ``foods`` in the same order.

        Carnivores share most of their prey, so overlap alone cannot tell
        them apart; the in-game order can. Neighbouring foods must be
        neighbours in the known list too, allowing one line OCR missed.
        The list scrolls, so any run of it may be visible.
        """

        if len(set(foods)) < MIN_FOODS:
            return None
        scores = sorted(
            ((_order_score(foods, known), name) for name, known in self.species.items()),
            reverse=True,
        )
        if not scores or scores[0][0] < MATCH_SHARE:
            return None
        if len(scores) > 1 and scores[0][0] - scores[1][0] < MATCH_MARGIN:
            return None
        return scores[0][1]

    def overlap(self, name: str, foods: Sequence[str]) -> float:
        """Share of ``foods`` that are on the species' known list."""

        seen = set(foods)
        return len(seen & set(self.species.get(name, ()))) / len(seen) if seen else 0.0

    def learn(self, name: str, foods: Sequence[str]) -> None:
        name = " ".join(name.split())
        if not name or len(set(foods)) < MIN_FOODS:
            return
        if self._merge(name, foods):
            self._save_learned(name)

    def _merge(self, name: str, foods: Sequence[str]) -> bool:
        known = self.species.setdefault(name, [])
        added = [food for food in foods if food not in known]
        known.extend(added)
        return bool(added)

    def _save_learned(self, name: str) -> None:
        if self.learned_path is None:
            return
        learned = _read_species(self.learned_path)
        learned[name] = self.species[name]
        try:
            self.learned_path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.learned_path.with_suffix(".json.tmp")
            temporary.write_text(
                json.dumps({"species": learned}, indent=2) + "\n", encoding="utf-8"
            )
            temporary.replace(self.learned_path)
        except OSError as exc:
            LOGGER.error("Learned species could not be saved: %s", exc)


def _order_score(foods: Sequence[str], known: Sequence[str]) -> float:
    position = {food: index for index, food in enumerate(known)}
    pairs = list(zip(foods, foods[1:]))
    hits = sum(
        1
        for first, second in pairs
        if first in position
        and second in position
        and 1 <= position[second] - position[first] <= 2
    )
    return hits / len(pairs) if pairs else 0.0


def _read_species(path: Path) -> dict[str, list[str]]:
    try:
        value: Any = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, json.JSONDecodeError) as exc:
        LOGGER.error("Species data could not be read from %s: %s", path, exc)
        return {}
    species = value.get("species") if isinstance(value, dict) else None
    if not isinstance(species, dict):
        return {}
    return {
        str(name): [str(food).lower() for food in foods]
        for name, foods in species.items()
        if isinstance(foods, list)
    }


def food_locations(
    food: str, layers: Mapping[str, Sequence[Mapping[str, Any]]]
) -> list[Mapping[str, Any]]:
    """Bundled map points for one in-game food, or [] if it is not mapped."""

    source = FOOD_SOURCES.get(food)
    if source is None:
        return []
    layer, prefix = source
    pattern = re.compile(rf"^{re.escape(prefix)}(?:\s+\d+)?$", re.IGNORECASE)
    return [
        item
        for item in layers.get(layer, ())
        if pattern.match(str(item.get("name", "")).strip())
    ]
