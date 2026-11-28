"""Shared dashboard taxonomy; original categories remain available to the lab."""

from .config import CATEGORIES

GROUPS = {
    "skincare": ("Skin Care", ("skincare",), "Skincare"),
    "hair": ("Hair Care", ("hair",), "Hair/Scalp"),
    "color-cosmetics": ("Color Cosmetics", ("lips", "eyes", "face", "nails"), "Makeup"),
    "fragrance": ("Fragrance", ("fragrance",), "Fragrance"),
    "body": ("Body Care", ("body",), "Body"),
}

PAIN_RANKS = {"skincare": (1, 2, 3, 4, 5), "hair": (6,)}
PAIN_LIMIT = 5


def category_members(category):
    if category == "ALL":
        return None
    if category in GROUPS:
        return GROUPS[category][1]
    if category in CATEGORIES:
        return (category,)
    raise ValueError("Select a valid category.")


def matches(categories, members):
    return members is None or any(category in members for category in categories)
