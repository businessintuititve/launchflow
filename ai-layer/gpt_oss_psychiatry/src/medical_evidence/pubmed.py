from __future__ import annotations

import xml.etree.ElementTree as ET
from typing import Iterable
import requests

from .config import NCBI_TOOL, NCBI_EMAIL, NCBI_API_KEY

BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"


class PubMedClient:
    def __init__(self, timeout: int = 30):
        self.timeout = timeout
        self.session = requests.Session()

    def _common(self) -> dict:
        params = {"tool": NCBI_TOOL}
        if NCBI_EMAIL:
            params["email"] = NCBI_EMAIL
        if NCBI_API_KEY:
            params["api_key"] = NCBI_API_KEY
        return params

    def search(self, query: str, retmax: int = 100, retstart: int = 0) -> list[str]:
        params = {
            **self._common(),
            "db": "pubmed",
            "term": query,
            "retmode": "json",
            "retmax": retmax,
            "retstart": retstart,
        }
        r = self.session.get(f"{BASE}/esearch.fcgi", params=params, timeout=self.timeout)
        r.raise_for_status()
        return r.json()["esearchresult"]["idlist"]

    def fetch_xml(self, pmids: Iterable[str]) -> str:
        ids = [str(x) for x in pmids]
        if not ids:
            return "<PubmedArticleSet />"

        params = {
            **self._common(),
            "db": "pubmed",
            "id": ",".join(ids),
            "retmode": "xml",
        }
        r = self.session.get(f"{BASE}/efetch.fcgi", params=params, timeout=self.timeout)
        r.raise_for_status()
        return r.text

    def fetch(self, pmids: Iterable[str]) -> list[dict]:
        xml_text = self.fetch_xml(pmids)
        root = ET.fromstring(xml_text)
        records = []

        for article in root.findall(".//PubmedArticle"):
            medline = article.find("MedlineCitation")
            art = medline.find("Article") if medline is not None else None
            if medline is None or art is None:
                continue

            pmid = _text(medline.find("PMID"))
            title = _itertext(art.find("ArticleTitle"))
            abstract = "\n".join(
                _itertext(x) for x in art.findall("./Abstract/AbstractText")
            ).strip()

            journal = _text(art.find("./Journal/Title"))
            pub_types = [
                _text(x)
                for x in art.findall("./PublicationTypeList/PublicationType")
                if _text(x)
            ]
            mesh = [
                _text(x.find("DescriptorName"))
                for x in medline.findall("./MeshHeadingList/MeshHeading")
                if _text(x.find("DescriptorName"))
            ]

            doi = ""
            pmcid = ""
            pubmed_data = article.find("PubmedData")
            if pubmed_data is not None:
                for aid in pubmed_data.findall("./ArticleIdList/ArticleId"):
                    kind = aid.attrib.get("IdType", "")
                    value = _text(aid)
                    if kind == "doi":
                        doi = value
                    elif kind == "pmc":
                        pmcid = value

            records.append(
                {
                    "pmid": pmid,
                    "pmcid": pmcid,
                    "doi": doi,
                    "title": title,
                    "abstract": abstract,
                    "journal": journal,
                    "publication_types": pub_types,
                    "mesh_terms": mesh,
                }
            )

        return records


def _text(elem) -> str:
    if elem is None:
        return ""
    return (elem.text or "").strip()


def _itertext(elem) -> str:
    if elem is None:
        return ""
    return "".join(elem.itertext()).strip()
