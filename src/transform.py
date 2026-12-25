from datetime import date
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data" / "raw" / "doab.csv"
OUTPUT = ROOT / "data" / "interim" / "books_base.csv"

COLUMNS = {
    "id": "book_id",
    "dc.title": "title",
    "dc.title.alternative": "alternative_title",
    "dc.contributor.author": "author",
    "dc.contributor.editor": "editor",
    "dc.date.issued": "publication_year",
    "dc.language": "language",
    "dc.type": "publication_type",
    "dc.description.abstract": "abstract",
    "dc.subject.classification.code": "subject_code",
    "dc.subject.classification.description": "subject",
    "dc.subject.other": "keywords",
    "oapen.relation.isPublishedBy_publisher.name": "publisher",
    "oapen.place.publication": "publication_place",
    "oapen.identifier.doi": "doi",
    "BITSTREAM_ISBN": "isbn",
    "BITSTREAM_License": "license",
    "oapen.pages": "pages",
    "dc.identifier.uri": "source_url",
    "BITSTREAM_Download_URL": "download_url",
}


def load_books(path):
    df = pd.read_csv(
        path,
        usecols=list(COLUMNS),
        dtype="string",
        keep_default_na=False,
        na_values=[""]
    )

    df = df.rename(columns=COLUMNS)
    books = df.loc[df["publication_type"] == "book"]

    return books[list(COLUMNS.values())].copy()


def clean_text(df):
    for column in df.columns:
        df[column] = df[column].str.strip().replace("", pd.NA)

    return df


def normalize_doi(series):
    return (
        series.str.lower()
        .str.replace(r"^doi:\s*", "", regex=True)
        .str.replace(r"^https?://(dx\.)?doi\.org/", "", regex=True)
        .str.strip()
        .replace("", pd.NA)
    )


def validate_year(series):
    valid_format = series.str.fullmatch(r"[0-9]{4}", na=False)
    years = pd.to_numeric(series.where(valid_format), errors="coerce")
    valid_range = years.between(1, date.today().year)

    return years.where(valid_range).astype("Int64")


def transform():
    books = load_books(INPUT)
    books = clean_text(books)

    books["doi_raw"] = books["doi"]
    books["doi"] = normalize_doi(books["doi"])

    books["publication_year_raw"] = books["publication_year"]
    books["publication_year"] = validate_year(books["publication_year"])

    books["year_review"] = (
        books["publication_year_raw"].notna()
        & books["publication_year"].isna()
    )

    books["doi_repeated"] = (
        books["doi"].notna()
        & books["doi"].duplicated(keep=False)
    )

    if books["book_id"].isna().any():
        raise ValueError("Missing book IDs")

    if not books["book_id"].is_unique:
        raise ValueError("Duplicate book IDs")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    books.to_csv(OUTPUT, index=False, encoding="utf-8")

    print(f"Books: {len(books):,}")
    print(f"Columns: {len(books.columns)}")
    print(f"Missing DOI: {books['doi'].isna().sum():,}")
    print(f"Unique DOI: {books['doi'].nunique():,}")
    print(f"Records sharing a DOI: {books['doi_repeated'].sum():,}")
    print(f"Missing publication year: {books['publication_year_raw'].isna().sum():,}")
    print(f"Years requiring review: {books['year_review'].sum():,}")
    print(f"File size: {OUTPUT.stat().st_size / 1024**2:.2f} MB")


if __name__ == "__main__":
    transform()
