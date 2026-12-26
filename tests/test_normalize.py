import unittest

import pandas as pd

from src.normalize import (
    normalize_languages,
    normalize_subjects,
    split_subjects,
)


class TestNormalization(unittest.TestCase):

    def test_embedded_semicolon(self):
        value = (
            "Business and Management;"
            "Business and the environment; "
            "\u2018green\u2019 approaches to business"
        )

        result = split_subjects(value)

        self.assertEqual(len(result), 2)
        self.assertEqual(
            result[1],
            "Business and the environment; "
            "\u2018green\u2019 approaches to business"
        )

    def test_html_entities(self):
        value = "Music;Western &quot;classical&quot; music"

        result = split_subjects(value)

        self.assertEqual(
            result,
            ["Music", 'Western "classical" music']
        )

    def test_missing_subject(self):
        self.assertEqual(split_subjects(pd.NA), [])

    def test_subject_alignment(self):
        books = pd.DataFrame({
            "book_id": ["001"],
            "subject_code": ["J;JB"],
            "subject": [
                "Society and Social Sciences;Society and culture: general"
            ]
        })

        pairs, review = normalize_subjects(books)

        self.assertEqual(len(pairs), 2)
        self.assertTrue(review.empty)

    def test_misaligned_subjects(self):
        books = pd.DataFrame({
            "book_id": ["001"],
            "subject_code": ["J;JB"],
            "subject": ["Society and Social Sciences"]
        })

        pairs, review = normalize_subjects(books)

        self.assertTrue(pairs.empty)
        self.assertEqual(len(review), 1)

    def test_multiple_languages(self):
        books = pd.DataFrame({
            "book_id": ["001", "002"],
            "language": ["eng;ger", "fre"]
        })

        codes, relations = normalize_languages(books)

        self.assertEqual(len(codes), 3)
        self.assertEqual(len(relations), 3)

    def test_duplicate_languages(self):
        books = pd.DataFrame({
            "book_id": ["001"],
            "language": ["eng;eng;ger"]
        })

        codes, relations = normalize_languages(books)

        self.assertEqual(len(relations), 2)


if __name__ == "__main__":
    unittest.main()
