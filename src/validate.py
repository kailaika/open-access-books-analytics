import re

import pandas as pd


def normalize_isbn(value):
    if pd.isna(value):
        return pd.NA

    return re.sub(r"[\s-]", "", value).upper()


def validate_isbn(value):
    if pd.isna(value):
        return "missing"

    if "," in value or ";" in value or "|" in value:
        return "review"

    if re.fullmatch(r"[0-9]{9}[0-9X]", value):
        digits = [int(n) for n in value[:9]]
        digits.append(10 if value[-1] == "X" else int(value[-1]))

        total = sum(
            digit * weight
            for digit, weight in zip(digits, range(10, 0, -1))
        )

        return "valid_isbn10" if total % 11 == 0 else "invalid_checksum"

    if re.fullmatch(r"[0-9]{13}", value):
        if not value.startswith(("978", "979")):
            return "invalid_prefix"

        total = sum(
            int(digit) * (1 if i % 2 == 0 else 3)
            for i, digit in enumerate(value)
        )

        return "valid_isbn13" if total % 10 == 0 else "invalid_checksum"

    return "invalid_format"


def validate_doi(value):
    if pd.isna(value):
        return "missing"

    if re.fullmatch(r"10\.[0-9]{4,9}/\S+", value):
        return "standard_format"

    return "review"
