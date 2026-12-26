"""Report likely secrets and personal data before they reach GitHub.

Usage: python check_sensitive.py [PATH ...]

Without paths, every text file that Git tracks or could track is
checked. Only the location and kind of each match are printed, never
the match itself. The exit status is 1 when something is found.
"""

import re
import subprocess
import sys
from pathlib import Path

PATTERNS = {
    "private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "access token": re.compile(
        r"\b(?:gh[pousr]_\w{20,}|github_pat_\w{20,}|sk-[\w-]{20,}"
        r"|AKIA[A-Z0-9]{16}|AIza[\w-]{30,}|xox[abprs]-[\w-]{10,}"
        r"|eyJ[\w-]{8,}\.[\w-]{8,}\.[\w-]+)"
    ),
    "password or key": re.compile(
        r"(?:password|passwd|secret|api[_-]?key|access[_-]?token)"
        r"[\"']?\s*[:=]\s*[\"']?[^\s\"'<\[]{6,}",
        re.IGNORECASE,
    ),
    "email address": re.compile(
        r"\b(?!noreply@|git@)[\w.+-]+@(?!example\.)[\w-]+(?:\.[\w-]+)+"
    ),
    "user folder": re.compile(
        r"(?:\bUsers|/home)[\\/]+(?!Public\b|runner\b)\w[\w.-]*",
        re.IGNORECASE,
    ),
    "IP address": re.compile(
        r"(?<![\w.])(?!127\.|0\.0\.0\.0)(?:\d{1,3}\.){3}\d{1,3}(?![\w.])"
    ),
}


def list_files() -> list[Path]:
    """Return the files that Git does not ignore."""
    result = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others",
         "--exclude-standard"],
        capture_output=True, check=True, encoding="utf-8",
    )
    paths = (Path(name) for name in result.stdout.split("\0") if name)
    return [path for path in paths if path.is_file()]


def find_sensitive(text: str) -> list[tuple[int, str]]:
    """Return the line number and kind of each sensitive value."""
    return [
        (row, kind)
        for row, line in enumerate(text.splitlines(), start=1)
        for kind, pattern in PATTERNS.items()
        if pattern.search(line)
    ]


def main() -> int:
    """Check the given files, or the whole repository, and report."""
    paths = [Path(name) for name in sys.argv[1:]] or list_files()
    found = False
    for path in paths:
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            print(f"{path}: not a text file, check it by hand")
            continue
        for row, kind in find_sensitive(text):
            found = True
            print(f"{path}:{row}: possible {kind}")
    if not found:
        print(f"{len(paths)} file(s) checked, nothing sensitive found.")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
