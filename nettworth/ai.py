"""The only code that calls an AI, so the provider can be changed in one place.

It runs Claude Code (`claude -p`) on the owner's Pro plan. The AI gets no tools, so
instructions hidden in a review cannot make it do anything.
"""

import json
import os
import subprocess
from collections.abc import Callable, Mapping
from typing import Any

CALLS_AT_ONCE = 8

# Takes instructions, the text to read and a JSON schema. Returns an answer in that schema.
Ask = Callable[[str, str, Mapping[str, Any]], Any]


class AIError(Exception):
    pass


def connect(model: str) -> Ask:
    """The real AI. Refuses if an API key is set, because Claude Code would bill it."""
    if os.environ.get("ANTHROPIC_API_KEY"):
        raise AIError("Unset ANTHROPIC_API_KEY first. Claude Code would bill it, not the Pro plan.")

    def ask(instructions: str, text: str, schema: Mapping[str, Any]) -> Any:
        command = ["claude", "-p", "--model", model, "--tools", "", "--safe-mode"]
        command += ["--strict-mcp-config", "--no-session-persistence", "--output-format", "json"]
        command += ["--system-prompt", instructions, "--json-schema", json.dumps(schema)]
        try:
            # The text goes in through stdin, because other programs can see command arguments.
            done = subprocess.run(command, input=text, capture_output=True, text=True, timeout=300)
            answer = json.loads(done.stdout)
        except FileNotFoundError as error:
            raise AIError("Could not find the claude command. Install Claude Code.") from error
        except subprocess.TimeoutExpired as error:
            raise AIError("Claude Code did not answer within 5 minutes.") from error
        except json.JSONDecodeError as error:
            raise AIError(f"Claude Code failed: {done.stderr.strip()[:500]}") from error
        if answer.get("is_error"):  # includes reaching the plan's limit, and says when it resets
            raise AIError(f"Claude Code stopped: {answer.get('result') or answer.get('subtype')}")
        if "structured_output" not in answer:
            raise AIError("Claude Code did not answer in the format asked for.")
        return answer["structured_output"]

    return ask
