# Open Access Books Analytics

Analysis of 106,354 open-access book records from the Directory of Open Access Books (DOAB) using Python, PostgreSQL, and Power BI.

## Dataset

Source: [Directory of Open Access Books](https://www.doabooks.org/en/librarians/doab-metadata)

The original dataset contains 116,980 records across 45 metadata fields. Book chapters were excluded to maintain a consistent unit of analysis.

| Description | Count |
|---|---:|
| Original records | 116,980 |
| Book records | 106,354 |
| Excluded chapters | 10,626 |
| Publishers | 889 |
| Language codes | 87 |
| Subject codes | 3,062 |
| Unique DOI values | 90,510 |

## Dashboard

### Collection overview

![Collection overview](images/collection_overview.webp)

English accounts for 59,992 book records, followed by German (16,882) and French (14,233). Multilingual books are counted once per language.

The publication trend covers 2000–2025. Summary figures include the full collection.

### Publishing patterns

![Publishing patterns](images/publishing_patterns.webp)

MDPI and IntechOpen account for 17.5% of the collection, with 10,178 and 8,435 records respectively.

Society and Social Sciences is the most frequent subject classification, appearing in 23,937 records.

CC BY-NC-ND and CC BY are the two most frequently identified licenses.

### Metadata quality

![Metadata quality](images/metadata_quality.webp)

| Field | Completeness |
|---|---:|
| Title | 100.00% |
| Publication year | 99.57% |
| Language | 99.35% |
| Publisher | 98.83% |
| ISBN | 95.30% |
| License | 92.90% |
| DOI | 86.73% |
| Abstract | 84.52% |
| Subject | 81.54% |
| Pages | 75.66% |

Page count and subject classification have the lowest completeness rates among the fields assessed.

## Metadata Assessment

### Contributor coverage

Of the 46,051 books without an author credit, 44,710 list an editor. Only 1,341 records lack both author and editor credits.

Author and editor roles were retained separately.

### Duplicate detection

After DOI normalization, 1,679 DOI values were shared across 3,405 records. Comparing titles and valid ISBNs produced 1,799 record pairs.

| Classification | Pairs |
|---|---:|
| Strong candidate | 489 |
| Possible edition | 410 |
| Identifier conflict | 368 |
| Metadata variation | 251 |
| Insufficient evidence | 141 |
| Possible duplicate | 134 |
| Identifier review | 6 |

Records were retained for review because shared identifiers may also occur across editions and publication formats.

### ISBN validation

| Validation result | Entries |
|---|---:|
| Valid ISBN-13 | 100,373 |
| Valid ISBN-10 | 515 |
| Invalid format | 411 |
| Invalid checksum | 71 |
| Invalid prefix | 4 |

Counts refer to ISBN entries. A book may contain multiple ISBNs.

## Database

The PostgreSQL database stores books, publishers, contributors, identifiers, languages, and subject classifications in related tables.

![Database ER diagram](images/database_erd.png)

## Project Structure

- `dashboard/` - Power BI project and theme
- `data/` - Raw, intermediate, and processed datasets
- `images/` - Dashboard screenshots and database diagram
- `notebooks/` - Data profiling and cleaning
- `sql/` - Database schema and analytical queries
- `src/` - Data extraction, transformation, and validation
- `tests/` - Unit tests

## Tech Stack

- Python 3.13
- Pandas, NumPy, Requests
- Matplotlib, Seaborn
- PostgreSQL
- Power BI, Power Query, DAX
- Jupyter Notebook
- Git

## Installation

### Requirements

- Python 3.13
- PostgreSQL 17
- Power BI Desktop

### Environment setup

Clone the repository.

```bash
git clone https://github.com/kailaika/open-access-books-analytics.git
cd open-access-books-analytics
```

Create a virtual environment and install dependencies.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### Database configuration

Create an empty PostgreSQL database.

```sql
CREATE DATABASE doab_analytics;
```

Copy the environment configuration template.

```powershell
Copy-Item .env.example .env
```

Update the connection settings in `.env` if needed.

```dotenv
DB_HOST=localhost
DB_PORT=5432
DB_NAME=doab_analytics
DB_USER=postgres
```

The database loader prompts for a password when `DB_PASSWORD` is not set.

### Data pipeline

Run the following commands from the project root in order.

```powershell
python -m src.extract
python -m src.transform
python -m src.clean
python -m src.normalize
python -m src.isbn
python -m src.finalize
python -m src.load
```

| Script | Purpose |
|---|---|
| `extract.py` | Download DOAB metadata |
| `transform.py` | Select book records and standardize bibliographic fields |
| `clean.py` | Validate identifiers and normalize license values |
| `normalize.py` | Separate languages, contributors, and subject classifications |
| `isbn.py` | Parse ISBN entries and publication formats |
| `finalize.py` | Prepare relational tables and run integrity checks |
| `load.py` | Create the database schema and import processed records |

The loader executes `sql/schema.sql` automatically. It stops if the `doab` schema already contains tables to prevent accidental replacement of existing data.

The source dataset is updated over time. Repeating the extraction may produce different record counts from those reported here.

### SQL analysis

Run the analytical queries against the populated database.

```powershell
& "C:\Program Files\PostgreSQL\17\bin\psql.exe" -h localhost -U postgres -d doab_analytics -f sql/analysis.sql
```

### Power BI

Open `dashboard/powerbi/open_access_books.pbip` in Power BI Desktop.

Connect to the local PostgreSQL database and refresh the semantic model.

The report contains three pages.

- Collection overview
- Publishing patterns
- Metadata quality

### Testing

Run the unit tests from the project root.

```powershell
python -m unittest discover -s tests -v
```

## Project Files

- [Data profiling](notebooks/01_data_profiling.ipynb)
- [Data cleaning](notebooks/02_data_cleaning.ipynb)
- [Database schema](sql/schema.sql)
- [SQL analysis](sql/analysis.sql)
- [Power BI dashboard](dashboard/powerbi/open_access_books.pbip)

Raw datasets, database credentials, and Power BI cache files are excluded from the repository. Refreshing the dashboard requires access to the populated PostgreSQL database.

## Limitations

The findings reflect the DOAB metadata snapshot used in this project. Publication counts may differ from current DOAB statistics.

Metadata completeness measures the presence of a value. Its accuracy requires separate verification.

## Author

[Kaila Ika](https://github.com/kailaika)
