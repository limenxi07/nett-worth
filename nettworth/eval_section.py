"""What every section of the AI evaluation provides. Each AI task has one, in its own file."""

from dataclasses import dataclass
from typing import Protocol

from nettworth.ai import Ask


@dataclass(frozen=True)
class Result:
    score: str  # for example "94% on 80 tuning reviews"
    pass_mark: str
    passed: bool
    details: str  # Markdown: the baseline, example failures and anything readers should know


class Section(Protocol):
    @property
    def title(self) -> str: ...

    def calls(self, final: bool) -> int:
        """How many AI calls `run` will make."""

    def run(self, ask: Ask, final: bool) -> Result:
        """Test the AI. Use the examples kept aside only if this is the `final` run."""
