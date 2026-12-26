import html
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data" / "interim" / "books_cleaned.csv"
OUTPUT = ROOT / "data" / "interim" / "normalized"


def normalize_languages(books):
    languages = books[["book_id", "language"]].dropna().copy()

    languages["language"] = languages["language"].str.split(";")
    languages = languages.explode("language")

    languages["language_code"] = (
        languages["language"]
        .str.strip()
        .str.lower()
    )

    languages = languages.loc[
        languages["language_code"].ne(""),
        ["book_id", "language_code"]
    ].drop_duplicates()

    codes = (
        languages[["language_code"]]
        .drop_duplicates()
        .sort_values("language_code")
    )

    return codes, languages


def normalize_contributors(books):
    tables = []

    for role in ["author", "editor"]:
        contributors = books[["book_id", role]].dropna().copy()

        contributors["credit_raw"] = contributors[role].str.split(";")
        contributors = contributors.explode("credit_raw")
        contributors["credit_raw"] = contributors["credit_raw"].str.strip()

        contributors = contributors.loc[
            contributors["credit_raw"].ne("")
        ].copy()

        contributors["role"] = role

        contributors["position"] = (
            contributors.groupby("book_id").cumcount() + 1
        )

        pattern = (
            r"(?i)\s*\|\s*https?://orcid\.org/"
            r"(\d{4}-\d{4}-\d{4}-\d{3}[\dX])/?$"
        )

        contributors["orcid"] = (
            contributors["credit_raw"]
            .str.extract(pattern, expand=False)
            .str.upper()
        )

        contributors["name"] = (
            contributors["credit_raw"]
            .str.replace(pattern, "", regex=True)
            .str.strip()
        )

        contributors["needs_review"] = (
            contributors["name"].str.contains(
                r"\||orcid\.org",
                case=False,
                regex=True,
                na=False
            )
            | contributors["name"].eq("")
        )

        tables.append(
            contributors[
                [
                    "book_id",
                    "role",
                    "position",
                    "name",
                    "orcid",
                    "credit_raw",
                    "needs_review"
                ]
            ]
        )

    return pd.concat(tables, ignore_index=True)


def split_subjects(value):
    if pd.isna(value):
        return []

    text = html.unescape(value)

    label = (
        "Business and the environment; "
        "\u2018green\u2019 approaches to business"
    )

    protected = label.replace(";", "\uE000")
    text = text.replace(label, protected)

    return [
        item.strip().replace("\uE000", ";")
        for item in text.split(";")
    ]


def normalize_subjects(books):
    subjects = books[
        ["book_id", "subject_code", "subject"]
    ].dropna(
        how="all",
        subset=["subject_code", "subject"]
    ).copy()

    codes = subjects["subject_code"].fillna("").str.split(";")
    labels = subjects["subject"].map(split_subjects)

    aligned = (
        codes.str.len().eq(labels.str.len())
        & subjects["subject_code"].notna()
        & subjects["subject"].notna()
        & codes.map(lambda items: all(x.strip() for x in items))
        & labels.map(lambda items: all(items))
    )

    review = subjects.loc[~aligned].copy()
    pairs = subjects.loc[aligned].copy()

    pairs["subject_code"] = codes.loc[aligned]
    pairs["subject"] = labels.loc[aligned]

    pairs = pairs.explode(["subject_code", "subject"])

    pairs["subject_code"] = pairs["subject_code"].str.strip()
    pairs["subject"] = pairs["subject"].str.strip()

    return pairs.drop_duplicates(), review


def review_contributors(contributors):
    identified = contributors.dropna(subset=["orcid"])

    counts = identified.groupby("orcid")["name"].nunique()
    multiple_names = counts[counts > 1].index

    review = contributors.loc[
        contributors["orcid"].isin(multiple_names)
        | contributors["needs_review"]
    ].copy()

    review["review_reason"] = "unparsed_credit"

    review.loc[
        review["orcid"].isin(multiple_names),
        "review_reason"
    ] = "multiple_names_per_orcid"

    return review.sort_values(["orcid", "name"])


def save_table(df, name):
    path = OUTPUT / f"{name}.csv"
    df.to_csv(path, index=False, encoding="utf-8")
    print(f"{name}: {len(df):,} rows")


def main():
    books = pd.read_csv(
        INPUT,
        dtype="string",
        keep_default_na=False,
        na_values=[""]
    )

    if books["book_id"].isna().any() or not books["book_id"].is_unique:
        raise ValueError("Invalid book IDs")

    OUTPUT.mkdir(parents=True, exist_ok=True)

    languages, book_languages = normalize_languages(books)
    contributors = normalize_contributors(books)
    subject_pairs, subject_review = normalize_subjects(books)

    for table in [book_languages, contributors, subject_pairs, subject_review]:
        if not table["book_id"].isin(books["book_id"]).all():
            raise ValueError("Unknown book ID in related table")

    if book_languages.duplicated(["book_id", "language_code"]).any():
        raise ValueError("Duplicate language relationships")

    if contributors.duplicated(["book_id", "role", "position"]).any():
        raise ValueError("Duplicate contributor positions")

    save_table(languages, "languages")
    save_table(book_languages, "book_languages")
    save_table(contributors, "book_contributors")

    contributor_review = review_contributors(contributors)
    save_table(contributor_review, "contributor_review")

    save_table(subject_pairs, "subject_pairs")
    save_table(subject_review, "subject_review")

    if not subject_review.empty:
        raise ValueError("Unresolved subject records")

    if subject_pairs.groupby("subject_code")["subject"].nunique().gt(1).any():
        raise ValueError("Conflicting subject labels")

    if subject_pairs.duplicated(["book_id", "subject_code"]).any():
        raise ValueError("Duplicate subject relationships")

    if subject_pairs.isna().any().any():
        raise ValueError("Missing subject values")

    if subject_pairs.apply(lambda col: col.str.strip().eq("")).any().any():
        raise ValueError("Empty subject values")

    subjects = (
        subject_pairs[["subject_code", "subject"]]
        .drop_duplicates()
        .sort_values("subject_code")
        .reset_index(drop=True)
    )

    book_subjects = (
        subject_pairs[["book_id", "subject_code"]]
        .drop_duplicates()
        .reset_index(drop=True)
    )

    save_table(subjects, "subjects")
    save_table(book_subjects, "book_subjects")


    print("\nLanguage coverage")
    print(f"Books: {book_languages['book_id'].nunique():,}")

    print("\nContributor roles")
    print(contributors["role"].value_counts().to_string())

    print("\nContributor identifiers")
    print(f"ORCID available: {contributors['orcid'].notna().sum():,}")
    print(f"Review: {contributors['needs_review'].sum():,}")

    print("\nClassification")
    print(f"Aligned books: {subject_pairs['book_id'].nunique():,}")
    print(f"Review: {subject_review['book_id'].nunique():,}")


if __name__ == "__main__":
    main()
