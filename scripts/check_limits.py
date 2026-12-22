"""Fail when a function, class or file is longer than the project limits."""

from __future__ import annotations

import ast
import sys
from dataclasses import dataclass
from pathlib import Path

MAX_FUNCTION_LINES = 50
MAX_CLASS_LINES = 200
MAX_FILE_LINES = 400
EXCLUDED_DIRECTORY_NAMES = frozenset({".venv", "skills", "__pycache__", ".git", ".ruff_cache"})
EXIT_FAILURE = 1


@dataclass(frozen=True)
class Violation:
    """One limit that a piece of code breaks."""

    path: Path
    line: int
    description: str

    def __str__(self) -> str:
        """Format the violation as path:line: description."""
        return f"{self.path}:{self.line}: {self.description}"


class LimitChecker:
    """Measures the size of files, classes and functions."""

    def check_file(self, path: Path) -> list[Violation]:
        """Return every limit broken in one Python file."""
        source = path.read_text(encoding="utf-8")
        violations: list[Violation] = []
        line_count = len(source.splitlines())
        if line_count > MAX_FILE_LINES:
            violations.append(
                Violation(path, 1, f"file has {line_count} lines (max {MAX_FILE_LINES})")
            )
        violations.extend(self._check_nodes(path, ast.parse(source)))
        return violations

    def _check_nodes(self, path: Path, tree: ast.AST) -> list[Violation]:
        violations: list[Violation] = []
        for node in ast.walk(tree):
            violation = self._check_node(path, node)
            if violation is not None:
                violations.append(violation)
        return violations

    def _check_node(self, path: Path, node: ast.AST) -> Violation | None:
        if isinstance(node, ast.ClassDef):
            return self._measure(path, node, "class", MAX_CLASS_LINES)
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            return self._measure(path, node, "function", MAX_FUNCTION_LINES)
        return None

    @staticmethod
    def _measure(
        path: Path,
        node: ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef,
        kind: str,
        limit: int,
    ) -> Violation | None:
        length = (node.end_lineno or node.lineno) - node.lineno + 1
        if length <= limit:
            return None
        return Violation(
            path, node.lineno, f"{kind} '{node.name}' has {length} lines (max {limit})"
        )


def find_python_files(root: Path) -> list[Path]:
    """List Python files under root, skipping tool and environment folders."""
    return sorted(
        path
        for path in root.rglob("*.py")
        if not EXCLUDED_DIRECTORY_NAMES.intersection(path.relative_to(root).parts)
    )


def run(root: Path) -> list[Violation]:
    """Check every Python file under root."""
    checker = LimitChecker()
    return [violation for path in find_python_files(root) for violation in checker.check_file(path)]


def main() -> int:
    """Check the repository and return a process exit code."""
    violations = run(Path.cwd())
    sys.stderr.writelines(f"{violation}\n" for violation in violations)
    return EXIT_FAILURE if violations else 0


if __name__ == "__main__":
    sys.exit(main())
