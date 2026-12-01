"""The player's dinosaur, from its copied Skin Code, and its preferred foods."""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Any, Mapping, Sequence

LOGGER = logging.getLogger(__name__)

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

# Tab screen "Skin Code" copy: species name, digits, then RRGGBBAA colours,
# e.g. Beipiaosaurus010363636FF352A2AFF...
_SKIN_CODE = re.compile(r"^(?P<name>[A-Z][A-Za-z]{3,}?)\d+(?:[0-9A-Fa-f]{8})+$")


def parse_skin_code(text: str) -> str | None:
    """Return the species named by a copied skin code, or None."""

    match = _SKIN_CODE.match(text.strip())
    return match.group("name") if match else None


def load_species_foods(path: Path) -> dict[str, list[str]]:
    """Preferred Food list per species, in in-game order, lowercased."""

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
