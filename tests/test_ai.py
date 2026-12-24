"""Seam 9: the AI module, with the `claude` program replaced by a small script."""

import json
from base64 import b64decode
from collections.abc import Mapping
from pathlib import Path
from time import sleep
from typing import Any

import pytest
import yaml

from nettworth.ai import (
    CALLS_AT_ONCE,
    AIError,
    ask_all,
    connect,
    connect_to_files,
    latest_version,
    skip_unreadable,
)

SCHEMA = {"type": "object"}


def fake_claude(folder: Path, monkeypatch: pytest.MonkeyPatch, answer: str, code: int = 0) -> Path:
    """Put a `claude` on the PATH that records how it was called and prints `answer`."""
    (folder / "answer").write_text(answer)
    program = folder / "claude"
    program.write_text(
        f'#!/bin/sh\nprintf "%s\\n" "$@" > "{folder}/arguments"\n'
        f'cat > "{folder}/input"\ncat "{folder}/answer"\nexit {code}\n'
    )
    program.chmod(0o755)
    monkeypatch.setenv("PATH", f"{folder}:/bin:/usr/bin")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    return folder


def test_returns_the_structured_answer(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    answer = json.dumps({"is_error": False, "structured_output": {"ok": True}})
    fake_claude(tmp_path, monkeypatch, answer)
    assert connect("small-model")("INSTRUCTIONS", "REVIEW", SCHEMA) == {"ok": True}
    assert (tmp_path / "input").read_text() == "REVIEW"


def test_gives_the_ai_no_tools_and_keeps_review_text_out_of_the_command(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake_claude(tmp_path, monkeypatch, json.dumps({"is_error": False, "structured_output": {}}))
    connect("small-model")("INSTRUCTIONS", "REVIEW", SCHEMA)
    arguments = (tmp_path / "arguments").read_text().split("\n")
    assert arguments[arguments.index("--tools") + 1] == ""
    assert arguments[arguments.index("--model") + 1] == "small-model"
    assert "--strict-mcp-config" in arguments
    assert "REVIEW" not in arguments


def test_finds_which_version_a_model_name_means_today(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    used: dict[str, Any] = {"claude-small-9-1": {}, "claude-other-2-0": {}}  # Claude Code may use a second model
    fake_claude(tmp_path, monkeypatch, json.dumps({"is_error": False, "modelUsage": used}))
    assert latest_version("small") == "claude-small-9-1"
    arguments = (tmp_path / "arguments").read_text().split("\n")
    assert arguments[arguments.index("--model") + 1] == "small"


def test_stops_if_the_version_cannot_be_told(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake_claude(tmp_path, monkeypatch, json.dumps({"is_error": False, "modelUsage": {}}))
    with pytest.raises(AIError, match="which version"):
        latest_version("small")


def test_the_settings_name_no_fixed_version() -> None:
    models = yaml.safe_load((Path(__file__).parent.parent / "ai.yaml").read_text())
    assert set(models.values()) <= {"haiku", "sonnet", "opus"}


def test_refuses_to_run_when_an_api_key_would_be_billed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake_claude(tmp_path, monkeypatch, "")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    with pytest.raises(AIError, match="ANTHROPIC_API_KEY"):
        connect("small-model")
    assert not (tmp_path / "input").exists()


def test_passes_on_what_claude_says_when_the_plan_limit_is_reached(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    said = "You've hit your session limit · resets 3pm"
    fake_claude(tmp_path, monkeypatch, json.dumps({"is_error": True, "result": said}), code=1)
    with pytest.raises(AIError, match="session limit · resets 3pm"):
        connect("small-model")("INSTRUCTIONS", "REVIEW", SCHEMA)


@pytest.mark.parametrize(
    "answer",
    [
        "not json",
        json.dumps({"is_error": False, "result": "Hi"}),
        json.dumps({"is_error": True, "subtype": "error_during_execution"}),  # gives no reason
        json.dumps({}),
    ],
)
def test_an_answer_that_cannot_be_used_is_an_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, answer: str
) -> None:
    fake_claude(tmp_path, monkeypatch, answer)
    with pytest.raises(AIError):
        connect("small-model")("INSTRUCTIONS", "REVIEW", SCHEMA)


def test_says_so_when_claude_code_is_not_installed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setenv("PATH", str(tmp_path))
    with pytest.raises(AIError, match="claude"):
        connect("small-model")("INSTRUCTIONS", "REVIEW", SCHEMA)


def test_sends_a_photo_and_returns_the_structured_answer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    lines = [{"type": "system"}, {"type": "result", "structured_output": {"ok": True}}]
    fake_claude(tmp_path, monkeypatch, "\n".join(json.dumps(line) for line in lines) + "\n")
    photo = tmp_path / "photo.jpg"
    photo.write_bytes(b"JPEG BYTES")
    assert connect_to_files("small-model")("INSTRUCTIONS", photo, SCHEMA) == {"ok": True}

    (image,) = json.loads((tmp_path / "input").read_text())["message"]["content"]
    assert b64decode(image["source"]["data"]) == b"JPEG BYTES"
    arguments = (tmp_path / "arguments").read_text().split("\n")
    assert arguments[arguments.index("--tools") + 1] == ""


@pytest.mark.parametrize(
    ("name", "expected"), [("menu.pdf", "document"), ("menu.txt", "text"), ("menu.jpg", "image")]
)
def test_sends_each_kind_of_file_in_its_own_form(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str, expected: str
) -> None:
    fake_claude(tmp_path, monkeypatch, json.dumps({"structured_output": {}}))
    (tmp_path / name).write_text("Laksa 10.00")
    connect_to_files("small-model")("INSTRUCTIONS", tmp_path / name, SCHEMA)
    (content,) = json.loads((tmp_path / "input").read_text())["message"]["content"]
    assert content["type"] == expected
    if expected == "text":
        assert content["text"] == "Laksa 10.00"


def test_photos_also_refuse_to_run_when_an_api_key_would_be_billed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    with pytest.raises(AIError, match="ANTHROPIC_API_KEY"):
        connect_to_files("small-model")


@pytest.mark.parametrize("error", [AIError("limit"), KeyError("items"), OSError("bad photo")])
def test_any_failure_stops_new_calls_and_saves_answers_already_on_their_way(
    error: Exception, capsys: pytest.CaptureFixture[str]
) -> None:
    started, saved = [], []

    def ask(job: int) -> int:
        started.append(job)
        if job == 0:
            raise error
        sleep(0.05)
        return job

    with pytest.raises(type(error)):
        ask_all(range(100), ask, lambda job, answer: saved.append(answer))
    assert len(started) <= 2 * CALLS_AT_ONCE
    assert sorted(saved) == sorted(started)[1:]
    assert "100 of 100" not in capsys.readouterr().out


def test_a_failure_to_save_also_stops_new_calls() -> None:
    started = []

    def ask(job: int) -> None:
        started.append(job)
        sleep(0.01)

    def save(job: int, answer: None) -> None:
        raise OSError("disk full")

    with pytest.raises(OSError, match="disk full"):
        ask_all(range(100), ask, save)
    assert len(started) <= 4 * CALLS_AT_ONCE


def test_a_file_that_always_fails_is_skipped_only_while_the_ai_works() -> None:
    asked: list[str] = []

    def ask(instructions: str, file: Path, schema: Mapping[str, Any]) -> Any:
        asked.append(file.name)
        if file.name == "broken.jpg":
            raise AIError("Could not process image")
        return {"prices": True}

    schema: dict[str, Any] = {"properties": {"prices": {}}}
    nothing = {"prices": {"prices": False}}
    works = skip_unreadable(ask, nothing, lambda: True)
    assert works("", Path("good.jpg"), schema) == {"prices": True}
    assert works("", Path("broken.jpg"), schema) == {"prices": False}
    assert asked == ["good.jpg", "broken.jpg", "broken.jpg"]
    with pytest.raises(AIError, match="process image"):
        skip_unreadable(ask, nothing, lambda: False)("", Path("broken.jpg"), schema)
