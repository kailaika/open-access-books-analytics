import unittest

import pandas as pd

from src.isbn import parse_isbn, split_isbn
from src.validate import validate_isbn


class TestISBN(unittest.TestCase):

    def test_valid_isbn13(self):
        self.assertEqual(
            validate_isbn("9780306406157"),
            "valid_isbn13"
        )

    def test_valid_isbn10(self):
        self.assertEqual(
            validate_isbn("080442957X"),
            "valid_isbn10"
        )

    def test_invalid_checksum(self):
        self.assertEqual(
            validate_isbn("9780306406158"),
            "invalid_checksum"
        )

    def test_missing_isbn(self):
        self.assertEqual(validate_isbn(pd.NA), "missing")

    def test_invalid_format(self):
        self.assertEqual(validate_isbn("12345"), "invalid_format")

    def test_unicode_hyphen(self):
        isbn, _ = parse_isbn("978\u20110306406157")
        self.assertEqual(isbn, "9780306406157")

    def test_multiple_isbns(self):
        values = split_isbn("9780306406157, 080442957X")
        self.assertEqual(len(values), 2)

    def test_trailing_comma(self):
        values = split_isbn("9780306406157,")
        self.assertEqual(values, ["9780306406157"])

    def test_publication_format(self):
        isbn, publication_format = parse_isbn(
            "isbn (e-book): 978-0-306-40615-7"
        )

        self.assertEqual(isbn, "9780306406157")
        self.assertEqual(publication_format, "ebook")

    def test_spanish_formats(self):
        values = split_isbn(
            "impreso: 978-958-8474-90-8 "
            "electr\u00f3nico: 978-958-8474-91-5 "
            "epub: 978-958-8474-92-2"
        )

        self.assertEqual(len(values), 3)


if __name__ == "__main__":
    unittest.main()
