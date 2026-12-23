"""What every section of the AI evaluation provides. Each AI task has one, in its own file."""

from dataclasses import dataclass
from typing import Protocol

from nettworth.ai import AI


@dataclass(frozen=True)
class Result:
    score: str  # for example "94% on 80 tuning reviews"
    pass_mark: str
    passed: bool | None  # None means there is no pass mark
    details: str  # Markdown: the baseline, example failures and anything readers should know


class Section(Protocol):
    @property
    def title(self) -> str: ...

    def calls(self, final: bool) -> int:
        """How many AI calls `run` will make."""

    def run(self, ai: AI, final: bool) -> Result:
        """Test the AI. Use the examples kept aside only if this is the `final` run."""


def percent(share: float) -> str:
    return f"{share * 100:.1f}".removesuffix(".0") + "%"
