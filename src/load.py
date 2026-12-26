import csv
import os
from getpass import getpass
from pathlib import Path
from time import perf_counter

import psycopg
from dotenv import load_dotenv
from psycopg import sql


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
SCHEMA = ROOT / "sql" / "schema.sql"

load_dotenv(ROOT / ".env")

TABLES = [
    "publishers",
    "languages",
    "subjects",
    "books",
    "book_languages",
    "book_subjects",
    "book_contributors",
    "book_isbns",
    "contributor_review",
    "duplicate_candidates",
    "metadata_quality",
]


def connect():
    return psycopg.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", "doab_analytics"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD") or getpass("PostgreSQL password: "),
        connect_timeout=15
    )


def inspect_csv(path):
    csv.field_size_limit(100_000_000)

    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.reader(file)
        columns = next(reader)
        rows = sum(1 for _ in reader)

    if not columns or len(columns) != len(set(columns)):
        raise ValueError(f"Invalid CSV header: {path.name}")

    return columns, rows


def load_table(cursor, table, columns):
    path = DATA / f"{table}.csv"

    cursor.execute(
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = 'doab'
          AND table_name = %s
        ORDER BY ordinal_position
        """,
        (table,)
    )

    expected = [row[0] for row in cursor.fetchall()]

    if set(columns) != set(expected):
        raise ValueError(
            f"{table}: CSV columns do not match database.\n"
            f"CSV: {columns}\nDatabase: {expected}"
        )

    query = sql.SQL(
        "COPY doab.{} ({}) FROM STDIN "
        "WITH (FORMAT CSV, HEADER TRUE, ENCODING 'UTF8')"
    ).format(
        sql.Identifier(table),
        sql.SQL(", ").join(map(sql.Identifier, columns))
    )

    with path.open("rb") as file:
        with cursor.copy(query) as copy:
            while chunk := file.read(1024 * 1024):
                copy.write(chunk)

    cursor.execute(
        sql.SQL("SELECT COUNT(*) FROM doab.{}").format(
            sql.Identifier(table)
        )
    )

    return cursor.fetchone()[0]


def main():
    start = perf_counter()

    files = {}

    print("Checking source files...")

    for table in TABLES:
        path = DATA / f"{table}.csv"

        if not path.is_file():
            raise FileNotFoundError(path)

        files[table] = inspect_csv(path)

    print(f"Files available: {len(files)}")

    with connect() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT current_database()")
            database = cursor.fetchone()[0]

            if database != "doab_analytics":
                raise ValueError("Unexpected database")

            print(f"Connected to {database}")

            cursor.execute(
                """
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'doab'
                  AND table_type = 'BASE TABLE'
                """
            )

            existing = [row[0] for row in cursor.fetchall()]

            if existing:
                raise RuntimeError(
                    f"Existing tables found: {existing}. "
                    "Import stopped to protect existing data."
                )

            cursor.execute(
                SCHEMA.read_text(encoding="utf-8-sig")
            )

            print("Database schema created.\n")

            for table in TABLES:
                columns, expected = files[table]

                actual = load_table(cursor, table, columns)

                if actual != expected:
                    raise ValueError(
                        f"{table}: expected {expected}, got {actual}"
                    )

                print(f"{table:<25} {actual:>10,} rows")

            cursor.execute("ANALYZE doab.books")

    elapsed = perf_counter() - start

    print("\nImport completed.")
    print(f"Tables loaded: {len(TABLES)}")
    print(f"Duration: {elapsed:.2f} seconds")


if __name__ == "__main__":
    main()
