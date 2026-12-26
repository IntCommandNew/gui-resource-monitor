"""Report characters in code files that a keyboard cannot type.

Usage: python check_ascii.py [PATH ...]

Without paths, every code file that Git tracks or could track is
checked. The exit status is 1 when something is found.
"""

import subprocess
import sys
import unicodedata
from pathlib import Path

CODE_SUFFIXES = {".cfg", ".ini", ".json", ".ps1", ".py", ".qss", ".sql",
                 ".toml", ".txt", ".yaml", ".yml"}


def list_code_files() -> list[Path]:
    """Return the code files that Git does not ignore."""
    result = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others",
         "--exclude-standard"],
        capture_output=True, check=True, encoding="utf-8",
    )
    paths = (Path(name) for name in result.stdout.split("\0") if name)
    return [path for path in paths
            if path.suffix in CODE_SUFFIXES and path.is_file()]


def find_problems(path: Path) -> list[str]:
    """Return one message for each character outside printable ASCII."""
    problems: list[str] = []
    text = path.read_bytes().decode("utf-8")
    for row, line in enumerate(text.split("\n"), start=1):
        for column, char in enumerate(line.removesuffix("\r"), start=1):
            if char == "\t" or " " <= char <= "~":
                continue
            name = unicodedata.name(char, "unnamed character")
            code = ord(char)
            escape = f"\\u{code:04x}" if code < 0x10000 else f"\\U{code:08x}"
            problems.append(f"{path}:{row}:{column}: {name}, use {escape}")
    return problems


def main() -> int:
    """Check the given files, or the whole repository, and report."""
    paths = [Path(name) for name in sys.argv[1:]] or list_code_files()
    problems = [text for path in paths for text in find_problems(path)]
    print("\n".join(problems) or f"{len(paths)} file(s) checked, all ASCII.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
