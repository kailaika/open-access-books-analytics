import re
from urllib.parse import urlparse

import pandas as pd


CC_TYPES = {
    "by",
    "by-sa",
    "by-nd",
    "by-nc",
    "by-nc-sa",
    "by-nc-nd",
}

CC_VERSIONS = {"1.0", "2.0", "2.5", "3.0", "4.0"}


def parse_license(value):
    if pd.isna(value):
        return None, None, "missing"

    text = value.strip().lower()

    if text == "open access":
        return None, None, "access_only"

    if text == "all rights reserved":
        return None, None, "rights_reserved"

    url = urlparse(text)

    if url.scheme not in {"http", "https"}:
        return None, None, "review"

    if url.hostname not in {
        "creativecommons.org",
        "www.creativecommons.org"
    }:
        return None, None, "external_url"

    path = url.path.strip("/")

    match = re.fullmatch(
        r"licenses/([a-z-]+)/([0-9]\.[0-9])"
        r"(?:/(?:legalcode|deed)(?:\.[a-z_-]+)?)?",
        path
    )

    if match:
        code, version = match.groups()

        if code in CC_TYPES and version in CC_VERSIONS:
            return f"CC {code.upper()}", version, "recognized"

    if path in {
        "publicdomain/zero/1.0",
        "publicdomain/zero/1.0/legalcode"
    }:
        return "CC0", "1.0", "recognized"

    return None, None, "review"
