"""The only code that calls an AI, so the provider can be changed in one place.

It runs Claude Code (`claude -p`) on the owner's Pro plan. The AI gets no tools, so
instructions hidden in a review or photo cannot make it do anything.
"""

import json
import os
import subprocess
from base64 import b64encode
from collections.abc import Callable, Iterable, Mapping, Sequence
from concurrent.futures import Future, ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from typing import Any

CALLS_AT_ONCE = 8

# Takes instructions, the text to read and a JSON schema. Returns an answer in that schema.
Ask = Callable[[str, str, Mapping[str, Any]], Any]
# The same, but reads one file instead: a .jpg or .png picture, a .pdf or a .txt.
AskAboutFile = Callable[[str, Path, Mapping[str, Any]], Any]


@dataclass(frozen=True)
class AI:
    """One model, asked in either way."""

    ask: Ask
    ask_about_file: AskAboutFile


class AIError(Exception):
    pass


def connect(model: str) -> Ask:
    """The real AI. Refuses if an API key is set, because Claude Code would bill it."""
    _refuse_api_key()

    def ask(instructions: str, text: str, schema: Mapping[str, Any]) -> Any:
        return _run([*_command(model, instructions, schema), "--output-format", "json"], text)

    return ask


def connect_to_files(model: str) -> AskAboutFile:
    """The real AI, for photos and other files. Refuses if an API key is set, as `connect` does."""
    _refuse_api_key()

    def ask(instructions: str, file: Path, schema: Mapping[str, Any]) -> Any:
        message = {"type": "user", "message": {"role": "user", "content": [_content(file)]}}
        # Files can only be sent as a stream of messages, and the answer then comes as one too.
        stream = ["--input-format", "stream-json", "--output-format", "stream-json", "--verbose"]
        return _run([*_command(model, instructions, schema), *stream], json.dumps(message) + "\n")

    return ask


def _content(file: Path) -> dict[str, Any]:
    if file.suffix == ".txt":
        return {"type": "text", "text": file.read_text(encoding="utf-8")}
    kind, media_type = {
        ".jpg": ("image", "image/jpeg"),
        ".png": ("image", "image/png"),
        ".pdf": ("document", "application/pdf"),
    }[file.suffix]
    data = b64encode(file.read_bytes()).decode()
    return {"type": kind, "source": {"type": "base64", "media_type": media_type, "data": data}}


def ask_all[Job, Answer](
    jobs: Sequence[Job], ask: Callable[[Job], Answer], save: Callable[[Job, Answer], None]
) -> None:
    """Ask about every job, several at once, saving each answer as it arrives.

    After any failure the calls still waiting are cancelled, and answers already on their way are
    saved before the error is raised. Running again then only needs the jobs that were not saved.
    """
    failure: Exception | None = None
    saved = 0
    with ThreadPoolExecutor(max_workers=CALLS_AT_ONCE) as pool:
        calls = {pool.submit(ask, job): job for job in jobs}
        try:
            for call in as_completed(calls):
                if call.cancelled():
                    continue
                try:
                    save(calls[call], call.result())
                except Exception as error:  # a bug or bad photo must not use up the other calls
                    failure = failure or error
                    _cancel_waiting(calls)
                    continue
                saved += 1
                if saved % 20 == 0 or saved == len(jobs):
                    print(f"{saved} of {len(jobs)} calls done", flush=True)
        finally:
            _cancel_waiting(calls)  # also after Ctrl-C, or leaving `with` would run them all
    if failure:
        raise failure


def _cancel_waiting(calls: Iterable[Future[Any]]) -> None:
    for call in calls:
        call.cancel()  # does nothing to a call that has started


def _refuse_api_key() -> None:
    if os.environ.get("ANTHROPIC_API_KEY"):
        raise AIError("Unset ANTHROPIC_API_KEY first. Claude Code would bill it, not the Pro plan.")


def _command(model: str, instructions: str, schema: Mapping[str, Any]) -> list[str]:
    command = ["claude", "-p", "--model", model, "--tools", "", "--safe-mode"]
    command += ["--strict-mcp-config", "--no-session-persistence"]
    return [*command, "--system-prompt", instructions, "--json-schema", json.dumps(schema)]


def _run(command: list[str], sent: str) -> Any:
    try:
        # What the AI reads goes in through stdin, because other programs can see arguments.
        done = subprocess.run(command, input=sent, capture_output=True, text=True, timeout=300)
        answer = json.loads(done.stdout.strip().rpartition("\n")[2])  # the last line has the result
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
