from __future__ import annotations

import argparse
from urllib.parse import quote
import requests

BASE = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"


class PubChemClient:
    def __init__(self, timeout: int = 30):
        self.timeout = timeout
        self.session = requests.Session()

    def _name_url(self, name: str, operation: str, output: str = "JSON") -> str:
        encoded = quote(name, safe="")
        return f"{BASE}/compound/name/{encoded}/{operation}/{output}"

    def resolve_name(self, name: str) -> dict:
        r = self.session.get(self._name_url(name, "cids"), timeout=self.timeout)
        r.raise_for_status()
        cids = r.json().get("IdentifierList", {}).get("CID", [])
        return {"query": name, "cids": cids}

    def synonyms(self, name: str) -> list[str]:
        r = self.session.get(self._name_url(name, "synonyms"), timeout=self.timeout)
        r.raise_for_status()
        info = r.json().get("InformationList", {}).get("Information", [])
        return info[0].get("Synonym", []) if info else []

    def properties(self, name: str) -> dict:
        props = "MolecularFormula,MolecularWeight,InChIKey,CanonicalSMILES"
        r = self.session.get(
            self._name_url(name, f"property/{props}"),
            timeout=self.timeout,
        )
        r.raise_for_status()
        values = r.json().get("PropertyTable", {}).get("Properties", [])
        return values[0] if values else {}

    def pubmed_xrefs(self, name: str) -> list[int]:
        r = self.session.get(
            self._name_url(name, "xrefs/PubMedID"),
            timeout=self.timeout,
        )
        r.raise_for_status()
        info = r.json().get("InformationList", {}).get("Information", [])
        return info[0].get("PubMedID", []) if info else []

    def enrich(self, name: str) -> dict:
        return {
            "identity": self.resolve_name(name),
            "properties": self.properties(name),
            "synonyms": self.synonyms(name),
            "pubmed_xrefs": self.pubmed_xrefs(name),
        }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    args = parser.parse_args()
    print(PubChemClient().enrich(args.name))


if __name__ == "__main__":
    main()
