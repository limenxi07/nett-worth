"""Evaluation section: do two AI models find the same dishes in the trial places' reviews?

The public datasets have no Singapore food, so this is the only check on the reviews the app
really uses. Nobody has labelled those, so it can only show agreement, not accuracy.
"""

from collections.abc import Mapping
from pathlib import Path

from nettworth.ai import AI, Ask
from nettworth.dish_store import DishStore
from nettworth.dishes import Opinion, choose_dishes
from nettworth.eval_dishes import match_names
from nettworth.eval_section import Result, percent
from nettworth.find_dishes import counted_opinions, read_places, unread
from nettworth.reviews import ReviewStore

NOTES = """\
Two AI models read the same reviews of the trial places, each without seeing the other's answers. \
This is agreement, not accuracy: both can be wrong in the same way. That is more likely here \
because one company, Anthropic, made both models. It has no pass mark. It is here because the \
other two tests have no Singapore food.

A dish that only one model found in a review counts as a disagreement, and so does a different \
opinion. Dishes are matched if either name holds all of the other's words. \
The lists are from before `make dishes` joins names that mean the same dish."""


class AgreementSection:
    title = "Dish opinions, trial places"

    def __init__(
        self,
        places: Mapping[str, str],  # ID to name
        models: Mapping[str, tuple[Ask, DishStore]],  # exactly two, each with its own store
        review_store: ReviewStore,
        raw: Path,
    ) -> None:
        self.places, self.models = places, models
        self.review_store, self.raw = review_store, raw

    def calls(self, final: bool) -> int:
        return sum(len(self._unread(model)) for model in self.models)

    def run(self, ai: AI, final: bool) -> Result:
        for model, (ask, store) in self.models.items():
            read_places(self._unread(model), ask, model, self.review_store, store)

        both = agree = total = 0
        rows = []
        for place_id, name in self.places.items():
            first, second = (
                counted_opinions(place_id, self.review_store, store)
                for _, store in self.models.values()
            )
            for review, dishes in first.items():
                others = second[review]
                matches = match_names(list(dishes), list(others))
                pairs = [
                    (opinion, others[match])
                    for opinion, match in zip(dishes.values(), matches, strict=True)
                    if match is not None
                ]
                both += len(pairs)
                agree += sum(one is other for one, other in pairs)
                total += len(dishes) + len(others) - len(pairs)
            rows.append(f"| {name.replace('|', '/')} | {_lists(first)} | {_lists(second)} |")
        return Result(
            score=f"{percent(agree / total if total else 0)} agreement on {total} dish mentions",
            pass_mark="None",
            passed=None,
            details="\n".join(
                [
                    NOTES,
                    "",
                    f"The models gave the same opinion for {percent(agree / both if both else 0)} "
                    f"of the {both} mentions both models found.",
                    "",
                    "### What each model would list",
                    "",
                    f"| Place | {' | '.join(self.models)} |",
                    "|---|---|---|",
                    *rows,
                ]
            ),
        )

    def _unread(self, model: str) -> dict[str, dict[str, str]]:
        return unread(self.places, model, self.review_store, self.models[model][1], self.raw)


def _lists(opinions: Mapping[str, Mapping[str, Opinion]]) -> str:
    lists = choose_dishes(opinions.values())
    named = [("Order", lists.order), ("Skip", lists.skip)]
    shown = "; ".join(f"{title}: {', '.join(names)}" for title, names in named if names)
    return shown or "Not enough dish mentions"
