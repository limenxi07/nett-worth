"""Categories: any of Coffee, Matcha, Desserts and Drinks, or none (spec 6.12)."""

from collections.abc import Iterable, Sequence

from nettworth.menus import Dish, Kind, same_dish
from nettworth.place_type import is_bar, words
from nettworth.review_topics import Category
from nettworth.spend import SIZE

FEWEST_REVIEWERS = 3
FEWEST_ITEMS = 5
KINDS = {
    Category.COFFEE: Kind.COFFEE,
    Category.MATCHA: Kind.MATCHA,
    Category.DESSERTS: Kind.DESSERT,
    Category.DRINKS: Kind.ALCOHOL,
}
MAIN_WORDS = {
    Category.COFFEE: {"coffee", "espresso"},
    Category.MATCHA: {"matcha"},
    Category.DESSERTS: {
        "dessert", "patisserie", "pastry", "cake", "cupcake", "ice", "gelato", "yogurt", "donut",
        "chocolate", "confectionery", "sweets",
    },
}  # fmt: skip


def find_categories(
    google_categories: Sequence[str],
    reviews: Iterable[Iterable[Category]],
    dishes: Iterable[Dish],
) -> list[Category]:
    """Each category that Google's main category, enough reviewers or the menu supports.

    `reviews` holds the categories each counted review mentions.
    """
    main = google_categories[0] if google_categories else ""
    mentioned = [set(categories) for categories in reviews]
    menu = list(dishes)
    return [
        category
        for category in Category
        if _names(main, category)
        or sum(category in review for review in mentioned) >= FEWEST_REVIEWERS
        or _items(menu, KINDS[category]) >= FEWEST_ITEMS
    ]


def _names(main: str, category: Category) -> bool:
    if category is Category.DRINKS:
        return is_bar(main)
    return bool(words(main) & MAIN_WORDS[category])


def _items(dishes: Iterable[Dish], kind: Kind) -> int:
    """How many items of this kind the menu has. One item in several sizes counts once."""
    return len({same_dish(SIZE.sub("", dish.name).strip()) for dish in dishes if kind in dish.kinds})
