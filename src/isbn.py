import re
import unicodedata
from pathlib import Path

import pandas as pd

from src.validate import validate_isbn


ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data" / "interim" / "books_cleaned.csv"
OUTPUT = ROOT / "data" / "interim" / "normalized"

FORMATS = {
    "e-book": "ebook",
    "ebook": "ebook",
    "paperback": "paperback",
    "print": "print",
    "online": "online",
    "pdf": "pdf",
    "epub": "epub",
    "impreso": "print",
    "electronico": "ebook",
    "electr\u00f3nico": "ebook"
}


def split_isbn(value):
    text = re.sub(
        r"(?i)\s+(?=(?:impreso|electr[o\u00f3]nico|epub)\s*:)",
        ",",
        value
    )

    return [
        item.strip()
        for item in text.split(",")
        if item.strip()
    ]


def parse_isbn(value):
    text = unicodedata.normalize("NFKC", value).strip()

    pattern = (
        r"(?i)\((e-book|ebook|paperback|print|online|pdf|epub)\)"
        r"|^(impreso|electr[o\u00f3]nico|epub)\s*:"
    )

    match = re.search(pattern, text)

    publication_format = None

    if match:
        label = next(
            group for group in match.groups()
            if group is not None
        )

        publication_format = FORMATS.get(label.lower())

    text = re.sub(pattern, "", text)
    text = re.sub(r"(?i)^\s*isbn\s*:?\s*", "", text)

    text = re.sub(
        r"[\s\u200b-\u200f\ufeff\u2010-\u2015-]",
        "",
        text
    ).upper()

    return text or None, publication_format


def normalize_isbns(books):
    records = []

    for row in books.dropna(subset=["isbn_raw"]).itertuples():
        values = split_isbn(row.isbn_raw)

        for position, value in enumerate(values, 1):
            isbn, publication_format = parse_isbn(value)

            records.append({
                "book_id": row.book_id,
                "position": position,
                "isbn_raw": value,
                "isbn": isbn,
                "format": publication_format,
                "isbn_status": validate_isbn(isbn)
            })

    return pd.DataFrame(
        records,
        columns=[
            "book_id",
            "position",
            "isbn_raw",
            "isbn",
            "format",
            "isbn_status"
        ]
    )


def main():
    books = pd.read_csv(
        INPUT,
        usecols=["book_id", "isbn_raw"],
        dtype="string",
        keep_default_na=False,
        na_values=[""]
    )

    isbns = normalize_isbns(books)

    if not isbns["book_id"].isin(books["book_id"]).all():
        raise ValueError("Unknown book ID")

    if isbns.duplicated(["book_id", "position"]).any():
        raise ValueError("Duplicate ISBN positions")

    expected = set(books.dropna(subset=["isbn_raw"])["book_id"])
    actual = set(isbns["book_id"])

    if expected != actual:
        raise ValueError("ISBN coverage mismatch")

    OUTPUT.mkdir(parents=True, exist_ok=True)

    isbns.to_csv(
        OUTPUT / "book_isbns.csv",
        index=False,
        encoding="utf-8"
    )

    print(f"ISBN records: {len(isbns):,}")
    print(f"Books covered: {isbns['book_id'].nunique():,}")
    print(f"Distinct values: {isbns['isbn'].nunique():,}")

    print("\nISBN validation")
    print(isbns["isbn_status"].value_counts().to_string())

    print("\nISBN per book")
    print(
        isbns.groupby("book_id")
        .size()
        .value_counts()
        .sort_index()
        .to_string()
    )

    print("\nPublication formats")
    print(isbns["format"].value_counts().to_string())

    print("\nRemaining format exceptions")
    print(
        isbns.loc[
            isbns["isbn_status"] == "invalid_format",
            "isbn_raw"
        ].drop_duplicates().head(15).to_string(index=False)
    )


if __name__ == "__main__":
    main()
