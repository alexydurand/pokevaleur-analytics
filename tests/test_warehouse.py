"""The database, from the archive to the tables. All data here is invented."""

import subprocess
from datetime import date
from pathlib import Path

import duckdb
import pytest

import collect

WAREHOUSE = Path(__file__).parent.parent / "warehouse"
CARDS, SEALED = (1, 2, 3, 4), (5, 6, 7, 8)


def write_prices(data: Path, day: str, changes: dict[int, dict | None]) -> None:
    """Every product costs 1.5 except for these changes. None removes the product."""
    rows = {id: {"idProduct": id, "idCategory": 51 if id in CARDS else 52, "trend": 1.5, "low": 1.0}
            for id in CARDS + SEALED}
    for id, change in changes.items():
        rows[id] = None if change is None else rows.get(id, {"idProduct": id}) | change
    target = data / "archive" / "prices" / f"{day}.parquet"
    collect.write_parquet([row for row in rows.values() if row], collect.PRICE_COLUMNS, target)


def write_catalogue(data: Path, day: str, name: str) -> None:
    for folder, ids, category, set_id in (("singles", CARDS, 51, 10), ("nonsingles", SEALED, 52, 20)):
        rows = [
            {"idProduct": id, "name": name, "idCategory": category, "categoryName": folder,
             "idExpansion": set_id, "idMetacard": 0,
             "dateAdded": "0000-00-00 00:00:00" if id == 1 else "2025-06-01 10:00:00"}
            for id in ids
        ]
        target = data / "archive" / folder / f"{day}.parquet"
        collect.write_parquet(rows, collect.PRODUCT_COLUMNS, target)


@pytest.fixture
def data(tmp_path: Path) -> Path:
    write_prices(tmp_path, "2026-01-01", {})
    write_catalogue(tmp_path, "2026-01-01", "Old name")
    write_catalogue(tmp_path, "2026-01-03", "New name")  # nothing on 2026-01-02
    (tmp_path / "reference").mkdir()
    (tmp_path / "reference" / "set_names.csv").write_text(
        "set_id,name,language,tcgdex_id\n10,Forêt,fr,a1\n", encoding="utf-8"
    )
    return tmp_path


def build(data: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["dbt", "build", "--project-dir", WAREHOUSE, "--profiles-dir", WAREHOUSE,
         "--vars", f"{{data: '{data}'}}", "--target-path", data / "target",
         "--log-path", data / "logs"],
        cwd=data, capture_output=True, text=True,
    )


def test_tables(data: Path) -> None:
    write_prices(data, "2026-01-04", {
        4: {"trend": 0, "trend-holo": 2.5},  # a card that only exists in holo
        9: {"idCategory": 51, "trend": 3.0},  # a new card, not in the catalogue yet
    })
    result = build(data)
    assert result.returncode == 0, result.stdout

    query = duckdb.connect(data / "pokevaleur.duckdb", read_only=True).execute
    assert query("SELECT * FROM dim_dates ORDER BY day").fetchall() == [
        (date(2026, 1, 1), True, True),
        (date(2026, 1, 2), False, False),
        (date(2026, 1, 3), False, True),
        (date(2026, 1, 4), True, False),
    ]
    assert query("SELECT * FROM dim_products WHERE product_id IN (1, 5, 9) ORDER BY 1").fetchall() == [
        (1, "New name", "card", "singles", 10, None),
        (5, "New name", "sealed", "nonsingles", 20, date(2025, 6, 1)),
        (9, None, "card", None, None, None),
    ]
    assert query(
        "SELECT product_id, trend, trend_holo FROM fct_prices"
        " WHERE price_date = '2026-01-04' AND product_id IN (3, 4, 9) ORDER BY 1"
    ).fetchall() == [(3, 1.5, None), (4, None, 2.5), (9, 3.0, None)]
    assert query("SELECT count(*) FROM fct_prices").fetchall() == [(17,)]
    assert query("SELECT * FROM dim_sets ORDER BY 1").fetchall() == [
        (10, "Forêt", "fr", "a1"),
        (20, None, None, None),
    ]
    assert query("SELECT set_id, products, sealed_products FROM sets_without_name").fetchall() == [
        (20, 4, 4)
    ]


def test_abnormal_prices_are_detected(data: Path) -> None:
    # The sealed prices disappear, and a card has a negative price.
    write_prices(data, "2026-01-04", {id: None for id in SEALED} | {1: {"trend": -1.0}})
    result = build(data)
    assert result.returncode != 0
    failed = [line for line in result.stdout.splitlines() if "Failed" in line]
    for name in ("last_day_has_enough_trends", "prices_are_positive"):
        assert any(name in line for line in failed), result.stdout
