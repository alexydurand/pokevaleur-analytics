"""The collection, from the Cardmarket files to the archive. All data here is invented."""

import csv
import gzip
import json
from pathlib import Path

import duckdb
import pytest

import collect

PRODUCTS = 20


def price_file(day: str, count: int = PRODUCTS) -> dict:
    prices = [
        {column: 1.5 for column in collect.PRICE_COLUMNS} | {"idProduct": i, "idCategory": 51}
        for i in range(count, 0, -1)
    ]
    prices[0]["avg7"] = None
    del prices[0]["low-holo"]  # Cardmarket leaves out the holo prices of some products
    return {"version": 1, "createdAt": f"{day}T02:47:17+0100", "priceGuides": prices}


def product_file(day: str) -> dict:
    product = {
        "name": "Invented card", "idCategory": 51, "categoryName": "Pokémon Single",
        "idExpansion": 1, "idMetacard": 1, "dateAdded": "0000-00-00 00:00:00",
    }
    products = [{"idProduct": i} | product for i in range(1, PRODUCTS + 1)]
    return {"version": 1, "createdAt": f"{day}T10:42:11+0100", "products": products}


@pytest.fixture
def cardmarket(monkeypatch: pytest.MonkeyPatch) -> dict:
    """What Cardmarket has online: the tests change it, then run the collection."""
    online = {}

    def download(path: str) -> bytes:
        content = online[path]
        if isinstance(content, Exception):
            raise content
        return content if isinstance(content, bytes) else json.dumps(content).encode()

    monkeypatch.setattr(collect, "download", download)
    return online


def publish(online: dict, day: str, prices: object = None) -> None:
    online["priceGuide/price_guide_6.json"] = prices or price_file(day)
    online["productList/products_singles_6.json"] = product_file(day)
    online["productList/products_nonsingles_6.json"] = product_file(day)


def archived(data: Path, name: str = "prices") -> list[str]:
    return sorted(file.name for file in (data / "archive" / name).glob("*"))


def results(data: Path, name: str = "prices") -> list[str]:
    with (data / "log" / "runs.csv").open(encoding="utf-8") as log:
        return [line["result"] for line in csv.DictReader(log) if line["file"] == name]


def test_normal_day(tmp_path: Path, cardmarket: dict) -> None:
    publish(cardmarket, "2026-01-01")
    assert collect.main([str(tmp_path)]) == 0
    for name in collect.DATASETS:
        assert archived(tmp_path, name) == ["2026-01-01.parquet"]
        assert results(tmp_path, name) == ["archived"]

    file = tmp_path / "archive" / "prices" / "2026-01-01.parquet"
    rows = duckdb.connect().execute(
        f'SELECT idProduct, avg, avg7, "low-holo" FROM \'{file}\' ORDER BY idProduct DESC'
    ).fetchall()
    assert len(rows) == PRODUCTS
    assert rows[0] == (PRODUCTS, 1.5, None, None)
    assert rows[1] == (PRODUCTS - 1, 1.5, 1.5, 1.5)


def test_second_run_changes_nothing(tmp_path: Path, cardmarket: dict) -> None:
    publish(cardmarket, "2026-01-01")
    collect.main([str(tmp_path)])
    file = tmp_path / "archive" / "prices" / "2026-01-01.parquet"
    before = file.read_bytes()

    publish(cardmarket, "2026-01-01", price_file("2026-01-01", PRODUCTS + 1))
    assert collect.main([str(tmp_path)]) == 0
    assert archived(tmp_path) == ["2026-01-01.parquet"]
    assert file.read_bytes() == before
    assert results(tmp_path) == ["archived", "already archived"]


def with_price(**values: object) -> dict:
    content = price_file("2026-01-02")
    content["priceGuides"][5] |= values
    return content


def without_column(column: str) -> dict:
    content = price_file("2026-01-02")
    for price in content["priceGuides"]:
        price.pop(column, None)
    return content


@pytest.mark.parametrize(
    ("bad_file", "reason"),
    [
        (with_price(avg90=1.0), "added ['avg90']"),
        (without_column("trend"), "removed ['trend']"),
        (with_price(avg="1.5"), "unexpected value in avg"),
        (with_price(idProduct=1), "duplicate idProduct"),
        (price_file("2026-01-02") | {"version": 2}, "version 2"),
        (price_file("2026-01-02") | {"priceGuides": []}, "columns changed"),
        (json.dumps(price_file("2026-01-02")).encode()[:-50], "JSONDecodeError"),
        ({"error": "maintenance"}, "createdAt"),
        (price_file("2026-01-02", 23), "23 products, against 20 on 2026-01-01"),
        (price_file("2026-01-02", 17), "17 products, against 20 on 2026-01-01"),
    ],
)
def test_abnormal_file_is_set_aside(
    tmp_path: Path, cardmarket: dict, bad_file: object, reason: str
) -> None:
    publish(cardmarket, "2026-01-01")
    collect.main([str(tmp_path)])
    publish(cardmarket, "2026-01-02", bad_file)

    assert collect.main([str(tmp_path)]) == 1
    assert archived(tmp_path) == ["2026-01-01.parquet"]
    assert archived(tmp_path, "singles") == ["2026-01-01.parquet", "2026-01-02.parquet"]
    assert reason in (tmp_path / "log" / "runs.csv").read_text(encoding="utf-8").replace('""', '"')
    [aside] = (tmp_path / "refused").glob("*/price_guide_6.json.gz")
    assert gzip.decompress(aside.read_bytes()) == collect.download("priceGuide/price_guide_6.json")

    # The next scheduled run sees the same file: no second e-mail, no second copy.
    assert collect.main([str(tmp_path)]) == 0
    assert results(tmp_path) == ["archived", "refused", "already refused"]
    assert len(list((tmp_path / "refused").glob("*/*"))) == 1


@pytest.mark.parametrize("count", [18, 22])
def test_ten_percent_change_is_accepted(tmp_path: Path, cardmarket: dict, count: int) -> None:
    publish(cardmarket, "2026-01-01")
    collect.main([str(tmp_path)])
    publish(cardmarket, "2026-01-02", price_file("2026-01-02", count))
    assert collect.main([str(tmp_path)]) == 0
    assert archived(tmp_path) == ["2026-01-01.parquet", "2026-01-02.parquet"]


def test_refused_file_can_be_accepted_later(tmp_path: Path, cardmarket: dict) -> None:
    publish(cardmarket, "2026-01-01")
    collect.main([str(tmp_path)])
    publish(cardmarket, "2026-01-02", price_file("2026-01-02", 30))
    collect.main([str(tmp_path)])
    [folder] = (tmp_path / "refused").iterdir()

    assert collect.main([str(tmp_path), "--from", str(folder)]) == 1
    assert archived(tmp_path) == ["2026-01-01.parquet"]
    assert collect.main([str(tmp_path), "--from", str(folder), "--accept-count-change"]) == 0
    assert archived(tmp_path) == ["2026-01-01.parquet", "2026-01-02.parquet"]


def test_network_error_does_not_stop_the_other_files(tmp_path: Path, cardmarket: dict) -> None:
    publish(cardmarket, "2026-01-01", OSError("timed out"))
    assert collect.main([str(tmp_path)]) == 1
    assert results(tmp_path) == ["error"]
    assert archived(tmp_path, "nonsingles") == ["2026-01-01.parquet"]


def test_empty_import_folder_is_an_error(tmp_path: Path) -> None:
    with pytest.raises(SystemExit):
        collect.main([str(tmp_path), "--from", str(tmp_path)])
