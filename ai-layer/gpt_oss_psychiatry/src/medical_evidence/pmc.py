from __future__ import annotations

import argparse
from typing import Iterable
import requests

from .config import NCBI_TOOL, NCBI_EMAIL

IDCONV = "https://pmc.ncbi.nlm.nih.gov/tools/idconv/api/v1/articles/"
BIOC = "https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pmcoa.cgi"


class PMCClient:
    def __init__(self, timeout: int = 30):
        self.timeout = timeout
        self.session = requests.Session()

    def convert_ids(self, ids: Iterable[str]) -> list[dict]:
        ids = [str(x) for x in ids]
        if not ids:
            return []
        if len(ids) > 200:
            raise ValueError("PMC ID Converter accepts up to 200 IDs per request.")

        params = {
            "ids": ",".join(ids),
            "format": "json",
            "tool": NCBI_TOOL,
        }
        if NCBI_EMAIL:
            params["email"] = NCBI_EMAIL

        r = self.session.get(IDCONV, params=params, timeout=self.timeout)
        r.raise_for_status()
        return r.json().get("records", [])

    def pmid_to_pmcid(self, pmid: str) -> str | None:
        records = self.convert_ids([pmid])
        if not records:
            return None
        return records[0].get("pmcid")

    def fetch_bioc(self, article_id: str, fmt: str = "json", encoding: str = "unicode"):
        if fmt not in {"json", "xml"}:
            raise ValueError("fmt must be 'json' or 'xml'")
        if encoding not in {"unicode", "ascii"}:
            raise ValueError("encoding must be 'unicode' or 'ascii'")

        url = f"{BIOC}/BioC_{fmt}/{article_id}/{encoding}"
        r = self.session.get(url, timeout=self.timeout)
        r.raise_for_status()
        return r.json() if fmt == "json" else r.text


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pmid")
    parser.add_argument("--pmcid")
    args = parser.parse_args()

    target = args.pmid or args.pmcid
    if not target:
        parser.error("Provide --pmid or --pmcid")
    print(PMCClient().convert_ids([target]))


if __name__ == "__main__":
    main()
