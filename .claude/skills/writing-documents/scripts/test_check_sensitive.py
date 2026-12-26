"""Tests for the check that finds secrets and personal data."""

import sys
from pathlib import Path

import pytest
from check_sensitive import find_sensitive, main

# The samples are split so that the check does not report this file.
SENSITIVE = [
    ("-----BEGIN RSA " + "PRIVATE KEY-----", "private key"),
    ("token ghp_" + "a1B2" * 9, "access token"),
    ("sk-" + "ant-api03-" + "x" * 24, "access token"),
    ("password" + ": hunter2go", "password or key"),
    ('"api_key"' + ': "abcdef123"', "password or key"),
    ("write to ana.pop" + "@mail.test.ro", "email address"),
    ("C:\\Users" + "\\ana\\file.txt", "user folder"),
    ("C:\\\\Users" + "\\\\ana", "user folder"),
    ("/c/Users" + "/ana/x", "user folder"),
    ("/home" + "/ana/x", "user folder"),
    ("host 192.168" + ".1.20 answered", "IP address"),
]

HARMLESS = [
    "",
    "Python 3.14.11 and 3.13.15",
    "Co-Authored-By: Claude <noreply@anthropic.com>",
    "password: [REDACTED: password]",
    "C:\\Users\\[REDACTED: user name]\\file.txt",
    "listening on 127.0.0.1",
    "https://github.com/pbakaus/impeccable",
    "Users can view live CPU usage",
]


@pytest.mark.parametrize(("text", "kind"), SENSITIVE)
def test_sensitive_value_is_reported_with_its_line(
    text: str, kind: str
) -> None:
    """Each kind of sensitive value is found on the right line."""
    assert (2, kind) in find_sensitive(f"first line\n{text}\n")


@pytest.mark.parametrize("text", HARMLESS)
def test_harmless_text_is_not_reported(text: str) -> None:
    """Ordinary and already redacted text passes."""
    assert find_sensitive(text) == []


def test_report_does_not_repeat_the_secret(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A finding fails the check without printing the value."""
    log = tmp_path / "log.md"
    log.write_text("password" + ": hunter2go", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["check_sensitive.py", str(log)])
    assert main() == 1
    output = capsys.readouterr().out
    assert "log.md:1: possible password or key" in output
    assert "hunter2go" not in output
