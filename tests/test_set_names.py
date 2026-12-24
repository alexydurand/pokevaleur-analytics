"""The names of the sets, from TCGdex to the CSV file. All data here is invented."""

import csv
from pathlib import Path

import duckdb
import pytest

import set_names


def card(*products: int | None) -> dict:
    return {"variants_detailed": [{"thirdParty": {"cardmarket": id} if id else {}} for id in products]}


@pytest.fixture
def tcgdex(monkeypatch: pytest.MonkeyPatch) -> dict:
    """What TCGdex answers: the tests change it, then run the script."""
    answers = {
        "fr/sets": [{"id": "a1", "name": "Forêt"}, {"id": "a1tg", "name": "Galerie"}],
        "en/sets": [{"id": "a1", "name": "Forest"}, {"id": "b1", "name": "River"},
                    {"id": "c1", "name": "Empty"}],
        "fr/sets/a1": {"cards": [{"id": "a1-1"}, {"id": "a1-2"}]},
        "fr/sets/a1tg": {"cards": [{"id": "a1tg-1"}, {"id": "a1tg-2"}]},
        "en/sets/b1": {"cards": [{"id": "b1-1"}, {"id": "b1-2"}, {"id": "b1-3"}]},
        "en/sets/c1": {"cards": []},
        "fr/cards/a1-1": card(1, 2, 6),  # 6 is a variant, in a set of its own
        "fr/cards/a1-2": card(3),
        "fr/cards/a1tg-1": card(4),
        "fr/cards/a1tg-2": card(1),
        "en/cards/b1-1": card(None) | {"pricing": {"cardmarket": {"idProduct": 5}}},
        "en/cards/b1-2": card(7, 999),  # 999 is not in the archive
        "en/cards/b1-3": card(3),  # wrong link: this card is in the set of "Forêt"
    }
    monkeypatch.setattr(set_names, "get", answers.__getitem__)
    return answers


@pytest.fixture
def data(tmp_path: Path) -> Path:
    """Products 1 to 4 are in the Cardmarket set 10, products 5 and 7 in 20, product 6 in 30."""
    folder = tmp_path / "archive" / "singles"
    folder.mkdir(parents=True)
    duckdb.connect().execute(
        "COPY (SELECT * FROM (VALUES (1, 10), (2, 10), (3, 10), (4, 10), (5, 20), (6, 30), (7, 20))"
        f" products(idProduct, idExpansion)) TO '{folder / '2026-01-01.parquet'}'"
    )
    return tmp_path


def saved(data: Path) -> list[tuple]:
    with (data / "reference" / "set_names.csv").open(encoding="utf-8") as file:
        return [tuple(row.values()) for row in csv.DictReader(file)]


def test_names_in_french_then_english(data: Path, tcgdex: dict) -> None:
    assert set_names.main([str(data)]) == 0
    assert saved(data) == [("10", "Forêt", "fr", "a1"), ("20", "River", "en", "b1")]


def test_shorter_list_is_not_saved(data: Path, tcgdex: dict) -> None:
    set_names.main([str(data)])
    before = saved(data)
    tcgdex["en/sets/b1"] = {"cards": []}
    assert set_names.main([str(data)]) == 1
    assert saved(data) == before
