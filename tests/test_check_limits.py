import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from check_limits import MAX_CLASS_LINES, MAX_FILE_LINES, MAX_FUNCTION_LINES, LimitChecker  # noqa: E402


def _write(tmp_path: Path, source: str) -> Path:
    path = tmp_path / "sample.py"
    path.write_text(source, encoding="utf-8")
    return path


def test_clean_file_has_no_violations(tmp_path):
    path = _write(tmp_path, "def short():\n    return 1\n")
    assert LimitChecker().check_file(path) == []


def test_long_function_is_reported(tmp_path):
    body = "\n".join("    value = 1" for _ in range(MAX_FUNCTION_LINES))
    path = _write(tmp_path, f"def long_one():\n{body}\n")
    violations = LimitChecker().check_file(path)
    assert [v.description for v in violations if "function" in v.description]


def test_long_class_is_reported(tmp_path):
    methods = "\n".join(
        f"    def m{i}(self):\n        return {i}\n" for i in range(MAX_CLASS_LINES)
    )
    path = _write(tmp_path, f"class Big:\n{methods}\n")
    assert any("class" in v.description for v in LimitChecker().check_file(path))


def test_long_file_is_reported(tmp_path):
    path = _write(tmp_path, "\n".join("x = 1" for _ in range(MAX_FILE_LINES + 1)) + "\n")
    assert any("file" in v.description for v in LimitChecker().check_file(path))
