"""Convert the official UCI archive into the project's two-column CSV."""
from __future__ import annotations

import argparse
import csv
import io
import urllib.request
import zipfile
from pathlib import Path

ARCHIVE_URL = "https://archive.ics.uci.edu/static/public/331/sentiment+labelled+sentences.zip"
SOURCES = ("amazon_cells_labelled.txt", "imdb_labelled.txt", "yelp_labelled.txt")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", type=Path, help="Use a previously downloaded UCI ZIP archive")
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("reviews.csv"))
    args = parser.parse_args()
    archive_path = args.archive
    if archive_path is None:
        with urllib.request.urlopen(ARCHIVE_URL, timeout=30) as response:
            archive = zipfile.ZipFile(io.BytesIO(response.read()))
    else:
        archive = zipfile.ZipFile(archive_path)

    rows: list[tuple[str, str]] = []
    with archive:
        for source_name in SOURCES:
            member = next(name for name in archive.namelist() if name.endswith(source_name))
            with archive.open(member) as source:
                for line in io.TextIOWrapper(source, encoding="utf-8"):
                    review, label = line.rstrip("\r\n").rsplit("\t", 1)
                    sentiment = "positive" if label == "1" else "negative"
                    if review.strip():
                        rows.append((review.strip(), sentiment))

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as target:
        writer = csv.writer(target)
        writer.writerow(("review", "sentiment"))
        writer.writerows(rows)
    print(f"Wrote {len(rows)} labeled reviews to {args.output}")


if __name__ == "__main__":
    main()
