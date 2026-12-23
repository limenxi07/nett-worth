"""The only code that calls an AI, so the provider can be changed in one place.

It runs Claude Code (`claude -p`) on the owner's Pro plan. The AI gets no tools, so
instructions hidden in a review or photo cannot make it do anything.
"""

import json
import os
import subprocess
from base64 import b64encode
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

CALLS_AT_ONCE = 8

# Takes instructions, the text to read and a JSON schema. Returns an answer in that schema.
Ask = Callable[[str, str, Mapping[str, Any]], Any]
# The same, but reads one JPEG photo instead of text.
AskAboutPhoto = Callable[[str, Path, Mapping[str, Any]], Any]


class AIError(Exception):
    pass


def connect(model: str) -> Ask:
    """The real AI. Refuses if an API key is set, because Claude Code would bill it."""
    _refuse_api_key()

    def ask(instructions: str, text: str, schema: Mapping[str, Any]) -> Any:
        return _run([*_command(model, instructions, schema), "--output-format", "json"], text)

    return ask


def connect_to_photos(model: str) -> AskAboutPhoto:
    """The real AI, for photos. Refuses if an API key is set, as `connect` does."""
    _refuse_api_key()

    def ask(instructions: str, photo: Path, schema: Mapping[str, Any]) -> Any:
        data = b64encode(photo.read_bytes()).decode()
        source = {"type": "base64", "media_type": "image/jpeg", "data": data}
        content = [{"type": "image", "source": source}]
        message = {"type": "user", "message": {"role": "user", "content": content}}
        # Photos can only be sent as a stream of messages, and the answer then comes as one too.
        stream = ["--input-format", "stream-json", "--output-format", "stream-json", "--verbose"]
        return _run([*_command(model, instructions, schema), *stream], json.dumps(message) + "\n")

    return ask


def ask_all[Job, Answer](
    jobs: Sequence[Job], ask: Callable[[Job], Answer], save: Callable[[Job, Answer], None]
) -> None:
    """Ask about every job, several at once, saving each answer as it arrives.

    After a failure no more calls start, but answers already on their way are saved before the
    error is raised. Running again then only needs the jobs that were not saved.
    """
    failure: AIError | None = None
    with ThreadPoolExecutor(max_workers=CALLS_AT_ONCE) as pool:
        calls = {pool.submit(ask, job): job for job in jobs}
        for finished, call in enumerate(as_completed(calls), start=1):
            if call.cancelled():
                continue
            try:
                save(calls[call], call.result())
            except AIError as error:
                failure = failure or error
                for waiting in calls:
                    waiting.cancel()  # does nothing to calls that have already started
                continue
            if finished % 20 == 0 or finished == len(jobs):
                print(f"{finished} of {len(jobs)} calls done", flush=True)
    if failure:
        raise failure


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
