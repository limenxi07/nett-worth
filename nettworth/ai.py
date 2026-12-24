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


@dataclass(frozen=True)
class Model(AI):
    """One exact version of a model, so that saved answers record who gave them."""

    version: str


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


def latest_version(name: str) -> str:
    """The exact model that a name such as "haiku" means today, found by asking it something small.

    `ai.yaml` uses names, so the project moves to new versions by itself. Commands use the exact
    version, so that saved answers record who gave them, and a new version is asked again.
    """
    _refuse_api_key()
    schema = {"type": "object", "properties": {"ready": {"type": "boolean"}}}
    command = _command(name, "Answer that you are ready.", schema)
    used = _call([*command, "--output-format", "json"], "Ready?").get("modelUsage", {})
    versions: list[str] = [version for version in used if name in version]
    if len(versions) != 1:
        raise AIError(f"Claude Code did not say which version of {name} it used.")
    return versions[0]


def connect_model(name: str) -> Model:
    """The latest version of the model with this name, such as "haiku"."""
    version = latest_version(name)
    return Model(connect(version), connect_to_files(version), version)


def skip_unreadable(
    ask: AskAboutFile, nothing: Mapping[str, Any], is_working: Callable[[], bool]
) -> AskAboutFile:
    """Ask as `ask` does, but let one broken file be skipped, or it would stop every run.

    A file is skipped only if it fails twice while the AI still answers something else. Reaching
    the plan's limit fails there too, so that is still an error. `nothing` holds the answer to give
    for a skipped file, by the first field of the schema.
    """

    def ask_or_skip(instructions: str, file: Path, schema: Mapping[str, Any]) -> Any:
        for _ in range(2):
            try:
                return ask(instructions, file, schema)
            except AIError as error:
                failure = error
        if not is_working():
            raise failure
        print(f"Skipped a file no AI call could read: {file.name}", flush=True)
        return nothing[next(iter(schema["properties"]))]

    return ask_or_skip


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
    answer = _call(command, sent)
    if "structured_output" not in answer:
        raise AIError("Claude Code did not answer in the format asked for.")
    return answer["structured_output"]


def _call(command: list[str], sent: str) -> dict[str, Any]:
    """Run Claude Code and return everything it reports."""
    try:
        # What the AI reads goes in through stdin, because other programs can see arguments.
        done = subprocess.run(command, input=sent, capture_output=True, text=True, timeout=300)
        last_line = done.stdout.strip().rpartition("\n")[2]  # it has the result
        answer: dict[str, Any] = json.loads(last_line)
    except FileNotFoundError as error:
        raise AIError("Could not find the claude command. Install Claude Code.") from error
    except subprocess.TimeoutExpired as error:
        raise AIError("Claude Code did not answer within 5 minutes.") from error
    except json.JSONDecodeError as error:
        raise AIError(f"Claude Code failed: {done.stderr.strip()[:500]}") from error
    if answer.get("is_error"):  # includes reaching the plan's limit, and says when it resets
        raise AIError(f"Claude Code stopped: {answer.get('result') or answer.get('subtype')}")
    return answer
