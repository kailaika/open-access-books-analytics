import re
import unicodedata
from itertools import combinations
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
INTERIM = ROOT / "data" / "interim"
NORMALIZED = INTERIM / "normalized"
OUTPUT = ROOT / "data" / "processed"


def read_csv(path):
    return pd.read_csv(
        path,
        dtype="string",
        keep_default_na=False,
        na_values=[""]
    )


def normalize_title(value):
    if pd.isna(value):
        return ""

    value = unicodedata.normalize("NFKC", value).casefold()
    value = re.sub(r"[^\w\s]", " ", value)

    return " ".join(value.split())


def classify_duplicates(books, isbns):
    valid = isbns.loc[
        isbns["isbn_status"].isin(["valid_isbn10", "valid_isbn13"])
    ]

    isbn_map = valid.groupby("book_id")["isbn"].agg(set).to_dict()

    repeated = books.loc[
        books["doi"].notna()
        & books["doi"].duplicated(keep=False)
    ].copy()

    repeated["title_key"] = repeated["title"].map(normalize_title)

    results = []

    for doi, group in repeated.groupby("doi"):
        records = group.to_dict("records")

        for left, right in combinations(records, 2):
            a = isbn_map.get(left["book_id"], set())
            b = isbn_map.get(right["book_id"], set())

            same_title = (
                bool(left["title_key"])
                and left["title_key"] == right["title_key"]
            )

            shared = bool(a & b)

            if left["doi_status"] != "standard_format":
                category = "identifier_review"
            elif shared and same_title:
                category = "strong_candidate"
            elif shared:
                category = "metadata_variation"
            elif a and b and same_title:
                category = "possible_edition"
            elif a and b:
                category = "identifier_conflict"
            elif same_title:
                category = "possible_duplicate"
            else:
                category = "insufficient_evidence"

            results.append({
                "doi": doi,
                "book_id_a": left["book_id"],
                "book_id_b": right["book_id"],
                "title_a": left["title"],
                "title_b": right["title"],
                "shared_isbn": shared,
                "same_title": same_title,
                "category": category
            })

    return pd.DataFrame(
        results,
        columns=[
            "doi", "book_id_a", "book_id_b",
            "title_a", "title_b", "shared_isbn",
            "same_title", "category"
        ]
    )


def quality_report(books):
    fields = [
        "title",
        "publication_year",
        "language",
        "publisher",
        "doi",
        "isbn",
        "license",
        "abstract",
        "subject",
        "pages"
    ]

    missing = books[fields].isna().sum()

    report = pd.DataFrame({
        "field": fields,
        "total": len(books),
        "missing": missing.values,
        "available": len(books) - missing.values,
        "completeness_pct": (
            (1 - missing.values / len(books)) * 100
        ).round(2)
    })

    return report


def prepare_publishers(books):
    names = (
        books["publisher"]
        .dropna()
        .drop_duplicates()
        .sort_values()
        .reset_index(drop=True)
    )

    publishers = names.to_frame(name="publisher_name")
    publishers.insert(0, "publisher_id", range(1, len(publishers) + 1))

    lookup = publishers.set_index("publisher_name")["publisher_id"]

    books["publisher_id"] = books["publisher"].map(lookup).astype("Int64")

    return publishers


def save(df, name):
    df.to_csv(
        OUTPUT / f"{name}.csv",
        index=False,
        encoding="utf-8"
    )

    print(f"{name}: {len(df):,} rows")


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)

    books = read_csv(INTERIM / "books_cleaned.csv")

    tables = {
        name: read_csv(NORMALIZED / f"{name}.csv")
        for name in [
            "languages",
            "book_languages",
            "subjects",
            "book_subjects",
            "book_contributors",
            "book_isbns",
            "contributor_review"
        ]
    }

    if books["book_id"].isna().any():
        raise ValueError("Missing book IDs")

    if not books["book_id"].is_unique:
        raise ValueError("Duplicate book IDs")

    for name, table in tables.items():
        if "book_id" in table.columns:
            if not table["book_id"].isin(books["book_id"]).all():
                raise ValueError(f"Unknown book ID in {name}")

    if not tables["book_languages"]["language_code"].isin(
        tables["languages"]["language_code"]
    ).all():
        raise ValueError("Unknown language code")

    if not tables["book_subjects"]["subject_code"].isin(
        tables["subjects"]["subject_code"]
    ).all():
        raise ValueError("Unknown subject code")

    if tables["book_languages"].duplicated(
        ["book_id", "language_code"]
    ).any():
        raise ValueError("Duplicate language relationships")

    if tables["book_subjects"].duplicated(
        ["book_id", "subject_code"]
    ).any():
        raise ValueError("Duplicate subject relationships")

    if tables["book_isbns"]["book_id"].nunique() != books["isbn_raw"].notna().sum():
        raise ValueError("ISBN coverage mismatch")

    duplicates = classify_duplicates(books, tables["book_isbns"])

    quality = quality_report(books)

    publishers = prepare_publishers(books)

    columns = [
        "book_id",
        "title",
        "alternative_title",
        "publication_year",
        "publication_year_raw",
        "year_review",
        "publication_type",
        "publisher_id",
        "publication_place",
        "abstract",
        "keywords",
        "doi",
        "doi_raw",
        "doi_status",
        "doi_repeated",
        "license",
        "license_code",
        "license_version",
        "license_status",
        "pages",
        "source_url",
        "download_url"
    ]

    save(books[columns], "books")
    save(publishers, "publishers")

    for name, table in tables.items():
        save(table, name)

    save(duplicates, "duplicate_candidates")
    save(quality, "metadata_quality")

    print("\nDuplicate candidates")
    print(duplicates["category"].value_counts().to_string())

    print("\nMetadata completeness")
    print(quality.to_string(index=False))

    print("\nDataset integrity checks passed.")


if __name__ == "__main__":
    main()
