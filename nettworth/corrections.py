"""Applies the owner's corrections, which `overrides.py` reads, to a place.

Corrected charges, dishes and place types are used before nett prices and typical spend are worked
out. A corrected name, address or unit number is the one looked for on the official voucher
list. Any other field replaces what was found.
"""

from collections.abc import Callable, Iterable, Mapping
from dataclasses import replace
from typing import Any

from nettworth.menu_store import PlaceMenu
from nettworth.menus import (
    Charges,
    Dish,
    Promotion,
    Rates,
    same_dish,
    to_cent,
    unstated_charges,
    with_charges,
)
from nettworth.overrides import CORRECTABLE, LISTS
from nettworth.place_type import PlaceType
from nettworth.spend import typical_spend

# `publish` uses these before it works out the other fields.
USED_EARLY = {"cuisines", "place_type", "menu.charges", *LISTS}


def correct_menu(
    saved: PlaceMenu | None,
    changes: Mapping[str, Any],
    place_type: PlaceType,
    google_range: str,
    rates: Rates,
) -> tuple[PlaceMenu | None, list[str]]:
    """The menu and typical spend with these corrections, and which corrections had no effect.

    Charges come first, so that a corrected nett price is not charged again.
    """
    asked = [field for field in ("menu.charges", *LISTS) if field in changes]
    if not saved or not saved.menu or not (asked or "place_type" in changes):
        return saved, asked
    menu = saved.menu
    charges = changes.get("menu.charges")
    unstated = menu.charges in (Charges.ASSUMED_NETT, Charges.ESTIMATED)
    if not charges and unstated and "place_type" in changes:
        charges = unstated_charges(place_type)
    if charges and charges is not menu.charges:
        menu = with_charges(menu, charges, rates)

    ignored: list[str] = []
    dishes = []
    for dish, change in _matched("menu.dishes", menu.dishes, _dish_name, changes, ignored):
        if not _left_out(change, map(_dish_name, menu.dishes)):
            dishes.append(_corrected(dish, change))
    promotions = []
    for one, change in _matched(
        "menu.promotions", menu.promotions, _promotion_name, changes, ignored
    ):
        if not _left_out(change, map(_promotion_name, menu.promotions)):
            posted = change.get("month", one.posted)
            promotions.append(Promotion(_corrected(one.dish, change), posted))
    menu = replace(menu, dishes=tuple(dishes), promotions=tuple(promotions))
    spend = typical_spend(menu, google_range, place_type)
    return replace(saved, menu=menu, spend=spend, place_type=place_type), ignored


def _left_out(change: Mapping[str, Any], names: Iterable[str]) -> bool:
    """Whether the owner hid this dish, or said it is another one that is also on the menu."""
    other = change.get("same_as")
    return bool(change.get("hide") or (other and same_dish(other) in map(same_dish, names)))


def _dish_name(dish: Dish) -> str:
    return dish.name


def _promotion_name(promotion: Promotion) -> str:
    return promotion.dish.name


def _matched[T](
    field: str,
    found: Iterable[T],
    name: Callable[[T], str],
    changes: Mapping[str, Any],
    ignored: list[str],
) -> list[tuple[T, dict[str, Any]]]:
    """Each dish with its changes, if any. Names match whatever their capitals and word order."""
    typed = changes.get(field, {})
    by_name = {same_dish(one): change for one, change in typed.items()}
    matched = [(one, by_name.get(same_dish(name(one)), {})) for one in found]
    names = {same_dish(name(one)) for one, _ in matched}
    ignored += [f"{field} {one}" for one in typed if same_dish(one) not in names]
    return matched


def _corrected(dish: Dish, change: Mapping[str, Any]) -> Dish:
    fields = {key: change[key] for key in ("name", "description", "type") if key in change}
    if "nett_price" in change:
        price = change["nett_price"]
        # Typical spend also uses the printed price, so work it out from the same charges.
        printed = to_cent(price * dish.printed / dish.nett) if dish.nett else price
        # The owner's own figure is not an estimate.
        fields |= {"nett": price, "printed": printed, "nett_without_charges": None}
    dish = replace(dish, **fields)
    if "estimated" in change:
        dish = replace(dish, nett_without_charges=dish.printed if change["estimated"] else None)
    return dish


def correct_row(row: dict[str, Any], changes: Mapping[str, Any]) -> list[str]:
    """Replace fields of a place in the app's data file. Returns those that had no effect.

    A field in a group that is Unknown, such as one day's hours, cannot be shown by itself. The
    group is filled in only if all of its fields are given.
    """
    ignored = []
    for field, value in changes.items():
        if field in USED_EARLY:
            continue
        group, _, name = field.rpartition(".")
        if group and row[group] is None:
            whole = {one for one in CORRECTABLE if one.startswith(f"{group}.")}
            row[group] = {} if whole <= changes.keys() else None
        inside = row[group] if group else row
        if field == "menu.website" and inside is not None:
            # The next refresh reads it. Until then it is only shown if there are no prices, because
            # these did not come from it.
            no_effect = bool(inside["dishes"]) and inside["website"] != value
        elif field == "date_night":  # no Hawker place can have the tag
            no_effect = bool(value) and row["place_type"] == PlaceType.HAWKER
        else:
            no_effect = inside is None or (group == "menu" and not inside["dishes"])
        if no_effect:
            ignored.append(field)
        else:
            inside[name] = value
    return ignored
