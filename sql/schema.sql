CREATE SCHEMA IF NOT EXISTS doab;

SET search_path TO doab;

CREATE TABLE publishers (
    publisher_id INTEGER PRIMARY KEY,
    publisher_name TEXT NOT NULL UNIQUE
);

CREATE TABLE languages (
    language_code VARCHAR(3) PRIMARY KEY
);

CREATE TABLE subjects (
    subject_code TEXT PRIMARY KEY,
    subject TEXT NOT NULL
);

CREATE TABLE books (
    book_id UUID PRIMARY KEY,
    title TEXT NOT NULL,
    alternative_title TEXT,
    publication_year INTEGER,
    publication_year_raw TEXT,
    year_review BOOLEAN NOT NULL,
    publication_type TEXT NOT NULL,
    publisher_id INTEGER REFERENCES publishers(publisher_id),
    publication_place TEXT,
    abstract TEXT,
    keywords TEXT,
    doi TEXT,
    doi_raw TEXT,
    doi_status TEXT NOT NULL,
    doi_repeated BOOLEAN NOT NULL,
    license TEXT,
    license_code TEXT,
    license_version TEXT,
    license_status TEXT NOT NULL,
    pages TEXT,
    source_url TEXT,
    download_url TEXT
);

CREATE TABLE book_languages (
    book_id UUID REFERENCES books(book_id),
    language_code VARCHAR(3) REFERENCES languages(language_code),
    PRIMARY KEY (book_id, language_code)
);

CREATE TABLE book_subjects (
    book_id UUID REFERENCES books(book_id),
    subject_code TEXT REFERENCES subjects(subject_code),
    PRIMARY KEY (book_id, subject_code)
);

CREATE TABLE book_contributors (
    book_id UUID REFERENCES books(book_id),
    role TEXT NOT NULL,
    position INTEGER NOT NULL,
    name TEXT,
    orcid TEXT,
    credit_raw TEXT,
    needs_review BOOLEAN NOT NULL,
    PRIMARY KEY (book_id, role, position),
    CHECK (role IN ('author', 'editor')),
    CHECK (position > 0)
);

CREATE TABLE book_isbns (
    book_id UUID REFERENCES books(book_id),
    position INTEGER NOT NULL,
    isbn_raw TEXT,
    isbn TEXT,
    format TEXT,
    isbn_status TEXT NOT NULL,
    PRIMARY KEY (book_id, position),
    CHECK (position > 0)
);

CREATE TABLE contributor_review (
    book_id UUID NOT NULL,
    role TEXT NOT NULL,
    position INTEGER NOT NULL,
    name TEXT,
    orcid TEXT,
    credit_raw TEXT,
    needs_review BOOLEAN NOT NULL,
    review_reason TEXT NOT NULL,
    PRIMARY KEY (book_id, role, position),
    FOREIGN KEY (book_id, role, position)
        REFERENCES book_contributors(book_id, role, position)
);

CREATE TABLE duplicate_candidates (
    doi TEXT NOT NULL,
    book_id_a UUID REFERENCES books(book_id),
    book_id_b UUID REFERENCES books(book_id),
    title_a TEXT,
    title_b TEXT,
    shared_isbn BOOLEAN NOT NULL,
    same_title BOOLEAN NOT NULL,
    category TEXT NOT NULL,
    PRIMARY KEY (book_id_a, book_id_b),
    CHECK (book_id_a <> book_id_b)
);

CREATE TABLE metadata_quality (
    field TEXT PRIMARY KEY,
    total INTEGER NOT NULL,
    missing INTEGER NOT NULL,
    available INTEGER NOT NULL,
    completeness_pct NUMERIC(5,2) NOT NULL,
    CHECK (completeness_pct BETWEEN 0 AND 100),
    CHECK (missing + available = total)
);

CREATE INDEX idx_books_year
    ON books(publication_year);

CREATE INDEX idx_books_publisher
    ON books(publisher_id);

CREATE INDEX idx_books_doi
    ON books(doi);

CREATE INDEX idx_books_license
    ON books(license_code);

CREATE INDEX idx_language_code
    ON book_languages(language_code);

CREATE INDEX idx_subject_code
    ON book_subjects(subject_code);

CREATE INDEX idx_contributor_orcid
    ON book_contributors(orcid);

CREATE INDEX idx_isbn
    ON book_isbns(isbn);
