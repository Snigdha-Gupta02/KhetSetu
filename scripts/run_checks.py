"""Run ruff, the size check and the pytest suites of every package."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEST_FOLDERS = [
    ROOT,
    ROOT / "shared",
    ROOT / "services" / "core-service",
    ROOT / "services" / "ai-orchestrator",
    ROOT / "services" / "gateway",
    ROOT / "frontend",
]


def run_command(arguments: list[str], working_directory: Path) -> int:
    """Run one command and return its exit code."""
    return subprocess.run(arguments, cwd=working_directory, check=False).returncode  # noqa: S603


def collect_commands() -> list[tuple[list[str], Path]]:
    """Build the list of commands that make up the full check."""
    python = sys.executable
    commands = [
        ([python, "-m", "ruff", "check", "."], ROOT),
        ([python, "scripts/check_limits.py"], ROOT),
    ]
    commands.extend(
        ([python, "-m", "pytest", "-q"], folder)
        for folder in TEST_FOLDERS
        if (folder / "tests").is_dir()
    )
    return commands


def main() -> int:
    """Run every check and return a non-zero code if any failed."""
    failures = [
        command for command, folder in collect_commands() if run_command(command, folder) != 0
    ]
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
