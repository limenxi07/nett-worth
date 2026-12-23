"""Seam 9: the AI module, with the `claude` program replaced by a small script."""

import json
from base64 import b64decode
from pathlib import Path

import pytest

from nettworth.ai import AIError, connect, connect_to_photos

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
    assert connect_to_photos("small-model")("INSTRUCTIONS", photo, SCHEMA) == {"ok": True}

    (image,) = json.loads((tmp_path / "input").read_text())["message"]["content"]
    assert b64decode(image["source"]["data"]) == b"JPEG BYTES"
    arguments = (tmp_path / "arguments").read_text().split("\n")
    assert arguments[arguments.index("--tools") + 1] == ""


def test_photos_also_refuse_to_run_when_an_api_key_would_be_billed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    with pytest.raises(AIError, match="ANTHROPIC_API_KEY"):
        connect_to_photos("small-model")
