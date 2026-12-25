from pathlib import Path

import pandas as pd

from src.licenses import parse_license
from src.validate import normalize_isbn, validate_isbn, validate_doi


ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data" / "interim" / "books_base.csv"
OUTPUT = ROOT / "data" / "interim" / "books_cleaned.csv"


def clean_books():
    books = pd.read_csv(
        INPUT,
        dtype="string",
        keep_default_na=False,
        na_values=[""]
    )

    original_count = len(books)

    books["isbn_raw"] = books["isbn"]
    books["isbn"] = books["isbn_raw"].map(normalize_isbn)
    books["isbn_status"] = books["isbn"].map(validate_isbn)

    books["doi_status"] = books["doi"].map(validate_doi)

    license_values = books["license"].dropna().unique()

    license_lookup = {
        value: parse_license(value)
        for value in license_values
    }

    parsed = [
        license_lookup.get(value, (None, None, "missing"))
        if pd.notna(value)
        else (None, None, "missing")
        for value in books["license"]
    ]

    license_columns = [
        "license_code",
        "license_version",
        "license_status"
    ]

    books[license_columns] = pd.DataFrame(
        parsed,
        index=books.index,
        columns=license_columns
    )

    if len(books) != original_count:
        raise ValueError("Unexpected change in record count")

    if not books["book_id"].is_unique:
        raise ValueError("Duplicate book IDs")

    if books["book_id"].isna().any():
        raise ValueError("Missing book IDs")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    books.to_csv(OUTPUT, index=False, encoding="utf-8")

    print(f"Records: {len(books):,}")
    print(f"Columns: {len(books.columns)}")

    print("\nISBN validation")
    print(books["isbn_status"].value_counts().to_string())

    print("\nDOI validation")
    print(books["doi_status"].value_counts().to_string())

    print("\nLicense classification")
    print(books["license_status"].value_counts().to_string())

    print("\nLicense types")
    print(books["license_code"].value_counts().to_string())

    print("\nLicense versions")
    print(books["license_version"].value_counts().to_string())

    print(f"\nFile size: {OUTPUT.stat().st_size / 1024**2:.2f} MB")


if __name__ == "__main__":
    clean_books()
