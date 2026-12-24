"""Find the name of the Cardmarket sets with TCGdex, and save them in DATA/reference/set_names.csv.

Cardmarket gives the number of a set, not its name. TCGdex gives the Cardmarket number of each
card: a few cards per TCGdex set are enough to know which Cardmarket set it is.
Launched by hand when a new set comes out: about 1,100 small requests, half a minute.
"""

import argparse
import csv
import json
import sys
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import duckdb

BASE_URL = "https://api.tcgdex.net/v2/"
LANGUAGES = ("fr", "en")  # the first language that knows a set gives its name
COLUMNS = ("set_id", "name", "language", "tcgdex_id")


def get(path: str) -> dict | list:
    with urllib.request.urlopen(BASE_URL + path, timeout=60) as response:
        return json.load(response)


def cardmarket_sets(language: str, tcgdex_id: str, set_of_product: dict[int, int]) -> Counter:
    """Count, for four cards spread over a TCGdex set, the Cardmarket sets they belong to."""
    cards = get(f"{language}/sets/{tcgdex_id}")["cards"]
    votes = Counter()
    for position in {len(cards) * i // 4 for i in range(4)} if cards else ():
        card = get(f"{language}/cards/{cards[position]['id']}")
        products = {
            variant.get("thirdParty", {}).get("cardmarket")
            for variant in card.get("variants_detailed") or []
        }
        # Many older cards only have their number here.
        products.add(((card.get("pricing") or {}).get("cardmarket") or {}).get("idProduct"))
        votes.update({set_of_product[product] for product in products if product in set_of_product})
    return votes


def find_names(set_of_product: dict[int, int]) -> list[tuple]:
    sets = {}
    for language in LANGUAGES:
        for found in get(f"{language}/sets"):
            sets.setdefault(found["id"], (language, found["name"]))
    with ThreadPoolExecutor(6) as pool:
        votes = pool.map(lambda id: cardmarket_sets(sets[id][0], id, set_of_product), sets)
        names = {}
        # Sorted, so that a main set comes before its subset: swsh9 before swsh9tg.
        for tcgdex_id, counter in sorted(zip(sets, votes)):
            # The other sets are variants, code cards or championship decks: not the same set.
            for set_id, _ in counter.most_common(1):
                names.setdefault(set_id, tcgdex_id)
    return [(set_id, sets[id][1], sets[id][0], id) for set_id, id in sorted(names.items())]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path, help="folder of the data repository")
    args = parser.parse_args(argv)

    set_of_product = dict(duckdb.connect().execute(
        f"SELECT DISTINCT idProduct, idExpansion FROM '{args.data}/archive/singles/*.parquet'"
    ).fetchall())
    names = find_names(set_of_product)

    target = args.data / "reference" / "set_names.csv"
    if target.exists():
        with target.open(encoding="utf-8") as file:
            known = sum(1 for _ in csv.DictReader(file))
        if len(names) < known:
            print(f"only {len(names)} names, against {known} known: nothing is saved")
            return 1
    target.parent.mkdir(exist_ok=True)
    with target.open("w", newline="", encoding="utf-8") as output:
        csv.writer(output).writerows([COLUMNS, *names])
    print(f"{len(names)} names saved")
    return 0


if __name__ == "__main__":
    sys.exit(main())
