-- 01. Dataset overview

SELECT
    COUNT(*) AS total_books,
    COUNT(DISTINCT publisher_id) AS publishers,
    COUNT(DISTINCT doi) AS unique_doi,
    MIN(publication_year) AS earliest_year,
    MAX(publication_year) AS latest_year
FROM doab.books;


-- 02. Annual publication counts

SELECT
    publication_year,
    COUNT(*) AS total_books
FROM doab.books
WHERE publication_year >= 2000
GROUP BY publication_year
ORDER BY publication_year;


-- 03. Year-over-year publication growth

WITH annual AS (
    SELECT
        publication_year,
        COUNT(*) AS total_books
    FROM doab.books
    WHERE publication_year BETWEEN 1999
        AND EXTRACT(YEAR FROM CURRENT_DATE) - 1
    GROUP BY publication_year
),
growth AS (
    SELECT
        publication_year,
        total_books,
        LAG(total_books) OVER (
            ORDER BY publication_year
        ) AS previous_year,
        LAG(publication_year) OVER (
            ORDER BY publication_year
        ) AS previous_period
    FROM annual
)
SELECT
    publication_year,
    total_books,
    previous_year,
    CASE
        WHEN publication_year - previous_period = 1
        THEN ROUND(
            100.0 * (total_books - previous_year)
            / NULLIF(previous_year, 0), 2
        )
    END AS growth_pct
FROM growth
WHERE publication_year >= 2000
ORDER BY publication_year;


-- 04. Top 10 publishers

SELECT
    p.publisher_name,
    COUNT(*) AS total_books
FROM doab.books b
JOIN doab.publishers p
    ON b.publisher_id = p.publisher_id
GROUP BY p.publisher_id, p.publisher_name
ORDER BY total_books DESC, p.publisher_name
LIMIT 10;


-- 05. Publisher share of the collection

WITH publisher_counts AS (
    SELECT
        COALESCE(p.publisher_name, 'Unknown') AS publisher,
        COUNT(*) AS total_books
    FROM doab.books b
    LEFT JOIN doab.publishers p
        ON b.publisher_id = p.publisher_id
    GROUP BY p.publisher_id, p.publisher_name
)
SELECT
    publisher,
    total_books,
    ROUND(
        total_books * 100.0 / SUM(total_books) OVER (),
        2
    ) AS collection_share_pct
FROM publisher_counts
ORDER BY total_books DESC, publisher
LIMIT 15;


-- 06. Language distribution

SELECT
    l.language_code,
    COUNT(DISTINCT bl.book_id) AS total_books,
    ROUND(
        COUNT(DISTINCT bl.book_id) * 100.0
        / (SELECT COUNT(*) FROM doab.books),
        2
    ) AS coverage_pct
FROM doab.languages l
JOIN doab.book_languages bl
    ON l.language_code = bl.language_code
GROUP BY l.language_code
ORDER BY total_books DESC, l.language_code
LIMIT 15;


-- 07. Multilingual books

WITH multilingual AS (
    SELECT
        book_id,
        COUNT(*) AS language_count
    FROM doab.book_languages
    GROUP BY book_id
    HAVING COUNT(*) > 1
)
SELECT
    language_count,
    COUNT(*) AS total_books
FROM multilingual
GROUP BY language_count
ORDER BY language_count;


-- 08. Most frequent subject classifications

SELECT
    s.subject_code,
    s.subject,
    COUNT(DISTINCT bs.book_id) AS total_books
FROM doab.subjects s
JOIN doab.book_subjects bs
    ON s.subject_code = bs.subject_code
JOIN doab.books b
    ON bs.book_id = b.book_id
GROUP BY s.subject_code, s.subject
ORDER BY total_books DESC, s.subject_code
LIMIT 15;


-- 09. Recognized license distribution

SELECT
    license_code,
    license_version,
    COUNT(*) AS total_books
FROM doab.books
WHERE license_status = 'recognized'
GROUP BY license_code, license_version
ORDER BY total_books DESC, license_code;


-- 10. Contributor roles

SELECT
    role,
    COUNT(*) AS total_credits,
    COUNT(DISTINCT book_id) AS total_books,
    COUNT(DISTINCT name) AS distinct_names,
    COUNT(DISTINCT orcid) AS distinct_orcid
FROM doab.book_contributors
GROUP BY role
ORDER BY total_credits DESC;


-- 11. Metadata completeness

SELECT
    field,
    total,
    available,
    missing,
    completeness_pct
FROM doab.metadata_quality
ORDER BY completeness_pct, field;


-- 12. DOI coverage and format

SELECT
    COUNT(*) AS total_books,
    COUNT(
        CASE WHEN doi_status = 'standard_format' THEN 1 END
    ) AS standard_doi,
    COUNT(
        CASE WHEN doi_status = 'missing' THEN 1 END
    ) AS missing_doi,
    COUNT(
        CASE WHEN doi_status = 'review' THEN 1 END
    ) AS review_doi,
    ROUND(
        COUNT(doi) * 100.0 / COUNT(*),
        2
    ) AS doi_coverage_pct
FROM doab.books;


-- 13. ISBN validation results

SELECT
    isbn_status,
    COUNT(*) AS isbn_records,
    COUNT(DISTINCT book_id) AS total_books,
    ROUND(
        COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (),
        2
    ) AS record_share_pct
FROM doab.book_isbns
GROUP BY isbn_status
ORDER BY isbn_records DESC;


-- 14. Duplicate candidate classification

SELECT
    category,
    COUNT(*) AS record_pairs,
    ROUND(
        COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (),
        2
    ) AS pair_share_pct
FROM doab.duplicate_candidates
GROUP BY category
ORDER BY record_pairs DESC;


-- 15. Top three publishers per year

WITH annual_publishers AS (
    SELECT
        b.publication_year,
        p.publisher_name,
        COUNT(*) AS total_books
    FROM doab.books b
    JOIN doab.publishers p
        ON b.publisher_id = p.publisher_id
    WHERE b.publication_year BETWEEN 2020 AND 2025
    GROUP BY
        b.publication_year,
        p.publisher_id,
        p.publisher_name
),
ranked AS (
    SELECT
        publication_year,
        publisher_name,
        total_books,
        DENSE_RANK() OVER (
            PARTITION BY publication_year
            ORDER BY total_books DESC
        ) AS publisher_rank
    FROM annual_publishers
)
SELECT
    publication_year,
    publisher_rank,
    publisher_name,
    total_books
FROM ranked
WHERE publisher_rank <= 3
ORDER BY publication_year DESC, publisher_rank, publisher_name;
