"""Shared dashboard taxonomy; original categories remain available to the lab."""

from .config import CATEGORIES

GROUPS = {
    "skincare": ("Skin Care", ("skincare",), "Skincare"),
    "suncare": ("Sun Care & SPF", ("suncare",), "Skincare"),
    "face": ("Face & Base", ("face",), "Makeup"),
    "lips": ("Lip Color & Care", ("lips",), "Makeup"),
    "eyes": ("Eyes & Brows", ("eyes",), "Makeup"),
    "nails": ("Nail Care", ("nails",), "Makeup"),
    "hair": ("Hair & Scalp", ("hair",), "Hair/Scalp"),
    "fragrance": ("Fragrance", ("fragrance",), "Fragrance"),
    "body": ("Body & Bath", ("body",), "Body"),
}

PAIN_RANKS = {
    "skincare": (1, 2, 3, 4, 5),
    "suncare": (28, 29, 30, 31, 32),
    "face": (33, 34, 35, 36, 37),
    "lips": (38, 39, 40, 41, 42),
    "eyes": (43, 44, 45, 46, 47),
    "nails": (48, 49, 50, 51, 52),
    "hair": (6, 9, 10, 11, 12),
    "fragrance": (18, 19, 20, 21, 22),
    "body": (23, 24, 25, 26, 27),
}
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
