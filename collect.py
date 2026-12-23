"""Archive the Cardmarket files of the Pokémon products: one Parquet file per file and per day.

Each day is written once and never changed. A file that fails a check is set aside in
DATA/refused, and every run adds one line per file to DATA/log/runs.csv.
"""

import argparse
import csv
import gzip
import hashlib
import json
import sys
import tempfile
import urllib.request
from datetime import UTC, datetime
from http.client import HTTPException
from pathlib import Path

import duckdb

BASE_URL = "https://downloads.s3.cardmarket.com/productCatalog/"
AVERAGES = ("avg", "low", "trend", "avg1", "avg7", "avg30")
PRICE_COLUMNS = {
    "idProduct": "BIGINT",
    "idCategory": "BIGINT",
    **{name + suffix: "DOUBLE" for suffix in ("", "-holo") for name in AVERAGES},
}
PRODUCT_COLUMNS = {
    "idProduct": "BIGINT",
    "name": "VARCHAR",
    "idCategory": "BIGINT",
    "categoryName": "VARCHAR",
    "idExpansion": "BIGINT",
    "idMetacard": "BIGINT",
    "dateAdded": "VARCHAR",  # not a date: Cardmarket also writes "0000-00-00 00:00:00"
}
# Archive folder: path of the Cardmarket file, key of its list, columns.
DATASETS = {
    "prices": ("priceGuide/price_guide_6.json", "priceGuides", PRICE_COLUMNS),
    "singles": ("productList/products_singles_6.json", "products", PRODUCT_COLUMNS),
    "nonsingles": ("productList/products_nonsingles_6.json", "products", PRODUCT_COLUMNS),
}
PYTHON_TYPES = {"BIGINT": int, "DOUBLE": (int, float), "VARCHAR": str}
MAX_COUNT_CHANGE = 0.10


def download(path: str) -> bytes:
    with urllib.request.urlopen(BASE_URL + path, timeout=60) as response:
        return response.read()


def checked_rows(content: dict, key: str, columns: dict[str, str]) -> list[dict]:
    if set(content) != {"version", "createdAt", key} or content["version"] != 1:
        raise ValueError(f"unexpected header: {sorted(content)}, version {content.get('version')}")
    rows = content[key]
    # A row may omit columns (many have no holo price), but the whole file must have them all.
    found = set().union(*rows)
    if found != set(columns):
        added, removed = sorted(found - set(columns)), sorted(set(columns) - found)
        raise ValueError(f"columns changed: added {added}, removed {removed}")
    for column, sql_type in columns.items():
        for row in rows:
            value = row.get(column)
            if value is not None and not isinstance(value, PYTHON_TYPES[sql_type]):
                raise ValueError(f"unexpected value in {column}: {value!r}")
    ids = {row.get("idProduct") for row in rows}
    if None in ids or len(ids) != len(rows):
        raise ValueError("missing or duplicate idProduct")
    return rows


def check_count(count: int, target: Path) -> None:
    earlier = [file for file in target.parent.glob("*.parquet") if file.stem < target.stem]
    if not earlier:
        return
    last = max(earlier)
    previous = duckdb.connect().execute(f"SELECT count(*) FROM '{last}'").fetchall()[0][0]
    if abs(count - previous) > MAX_COUNT_CHANGE * previous:
        raise ValueError(f"{count} products, against {previous} on {last.stem}")


def write_parquet(rows: list[dict], columns: dict[str, str], target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    # Written next to the target, then renamed: a crash never leaves half a day in the archive.
    with tempfile.TemporaryDirectory(dir=target.parent) as folder:
        source, parquet = Path(folder, "rows.json"), Path(folder, "rows.parquet")
        source.write_text(json.dumps(rows))
        duckdb.connect().execute(
            f"COPY (SELECT * FROM read_json('{source}', format='array', columns={columns})"
            f" ORDER BY idProduct) TO '{parquet}' (FORMAT parquet, COMPRESSION zstd, COMPRESSION_LEVEL 19)"
        )
        parquet.rename(target)


def archive(name: str, raw: bytes, data: Path, accept_count_change: bool) -> tuple:
    """Archive one file, or set it aside. Return its day, the result, the row count and the reason."""
    path, key, columns = DATASETS[name]
    day = None
    try:
        content = json.loads(raw)
        day = datetime.fromisoformat(content["createdAt"]).date().isoformat()
        target = data / "archive" / name / f"{day}.parquet"
        if target.exists():
            return day, "already archived", None, None
        rows = checked_rows(content, key, columns)
        if not accept_count_change:
            check_count(len(rows), target)
        write_parquet(rows, columns, target)
        return day, "archived", len(rows), None
    except Exception as error:  # Whatever the reason, keep the file: Cardmarket has no history.
        folder = f"{day or 'unknown'}_{hashlib.sha256(raw).hexdigest()[:8]}"
        aside = data / "refused" / folder / f"{Path(path).name}.gz"
        reason = f"{type(error).__name__}: {error}"
        if aside.exists():
            return day, "already refused", None, reason
        aside.parent.mkdir(parents=True, exist_ok=True)
        aside.write_bytes(gzip.compress(raw))
        return day, "refused", None, reason


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path, help="folder of the data repository")
    parser.add_argument("--from", dest="source", type=Path,
                        help="import the .json.gz files of this folder instead of downloading")
    parser.add_argument("--accept-count-change", action="store_true",
                        help="archive even if the number of products changed by more than 10%%")
    args = parser.parse_args(argv)

    run_at = datetime.now(UTC).isoformat(timespec="seconds")
    lines = []
    for name, (path, _, _) in DATASETS.items():
        try:
            if args.source:
                file = args.source / f"{Path(path).name}.gz"
                if not file.exists():
                    continue
                raw = gzip.decompress(file.read_bytes())
            else:
                raw = download(path)
        except (OSError, EOFError, HTTPException) as error:
            outcome = (None, "error", None, f"{type(error).__name__}: {error}")
        else:
            outcome = archive(name, raw, args.data, args.accept_count_change)
        lines.append((run_at, name, *outcome))
        print(name, *(value for value in outcome if value is not None))
    if not lines:
        parser.error(f"no Cardmarket file in {args.source}")

    log = args.data / "log" / "runs.csv"
    log.parent.mkdir(parents=True, exist_ok=True)
    new = not log.exists()
    with log.open("a", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        if new:
            writer.writerow(("run_at", "file", "day", "result", "rows", "reason"))
        writer.writerows(lines)

    # A file already set aside fails only once, so the scheduled runs send one e-mail, not four.
    failures = {"refused", "error"} | ({"already refused"} if args.source else set())
    return int(any(line[3] in failures for line in lines))


if __name__ == "__main__":
    sys.exit(main())
