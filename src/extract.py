from pathlib import Path
from time import perf_counter

import requests
from tqdm import tqdm


URL = "https://memo.doabooks.org/file/oapen/DOAB.csv"
ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "raw" / "doab.csv"


def download_metadata():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    temporary = OUTPUT.with_suffix(".csv.part")
    start = perf_counter()

    with requests.get(URL, stream=True, timeout=60) as response:
        response.raise_for_status()

        if "text/html" in response.headers.get("Content-Type", ""):
            raise ValueError("Expected CSV, received HTML")

        size = int(response.headers.get("Content-Length", 0))

        with temporary.open("wb") as file, tqdm(
            total=size or None,
            unit="B",
            unit_scale=True,
            desc="Downloading DOAB",
        ) as progress:
            for chunk in response.iter_content(chunk_size=65536):
                file.write(chunk)
                progress.update(len(chunk))

    if temporary.stat().st_size == 0:
        raise ValueError("Downloaded file is empty")

    temporary.replace(OUTPUT)

    elapsed = perf_counter() - start
    size_mb = OUTPUT.stat().st_size / 1024**2

    print(f"File: {OUTPUT.name}")
    print(f"Size: {size_mb:.2f} MB")
    print(f"Duration: {elapsed:.2f} seconds")


if __name__ == "__main__":
    download_metadata()
