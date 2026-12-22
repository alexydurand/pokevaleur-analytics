"""This repository is public: it must never contain Cardmarket data or secrets."""

import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
DATA_SUFFIXES = {".parquet", ".duckdb", ".csv", ".gz", ".zip"}
# shortcut: a raw extract below this size is not detected, lower it if one ever slips in.
MAX_JSON_BYTES = 200_000


def is_forbidden(name: str, size: int) -> bool:
    path = Path(name.lower())
    if path.name == ".env" or path.name.startswith(".env."):
        return True
    return path.suffix in DATA_SUFFIXES or (path.suffix == ".json" and size > MAX_JSON_BYTES)


@pytest.mark.parametrize(
    ("name", "size", "expected"),
    [
        ("archive/2026-12-22.parquet", 10, True),
        ("prices.CSV", 10, True),
        ("price_guide_6.json", 16_000_000, True),
        ("price_guide_6.json.gz", 10, True),
        ("site/.env", 10, True),
        (".env.local", 10, True),
        (".claude/settings.json", 500, False),
        ("tests/test_public_repo.py", 500, False),
    ],
)
def test_is_forbidden(name: str, size: int, expected: bool) -> None:
    assert is_forbidden(name, size) is expected


def test_repository_has_no_data_or_secret() -> None:
    # Tracked files, plus new files that git would add.
    output = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout
    files = [name for name in output.split("\0") if (ROOT / name).is_file()]
    assert files, "git lists no file: this check would pass without checking anything"
    assert [f for f in files if is_forbidden(f, (ROOT / f).stat().st_size)] == []
