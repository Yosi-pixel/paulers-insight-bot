"""Live PubMed E-utilities search service (free, official NCBI API)."""

from __future__ import annotations

import logging
import xml.etree.ElementTree as ET
from dataclasses import dataclass

import httpx

logger = logging.getLogger(__name__)

ESEARCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
EFETCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"


@dataclass(frozen=True)
class PubMedArticle:
    pmid: str
    title: str
    authors: str
    year: str
    journal: str
    abstract: str
    pmc_id: str = ""

    @property
    def pubmed_url(self) -> str:
        return f"https://pubmed.ncbi.nlm.nih.gov/{self.pmid}/"

    @property
    def pmc_url(self) -> str:
        return f"https://pmc.ncbi.nlm.nih.gov/articles/{self.pmc_id}/" if self.pmc_id else ""


def parse_pubmed_xml(xml_text: str) -> list[PubMedArticle]:
    """Parse PubMed efetch XML into structured PubMedArticle objects."""
    articles: list[PubMedArticle] = []
    root = ET.fromstring(xml_text)

    for node in root.findall(".//PubmedArticle"):
        pmid = (node.findtext(".//MedlineCitation/PMID") or "").strip()
        if not pmid:
            continue

        title_el = node.find(".//Article/ArticleTitle")
        title = "".join(title_el.itertext()).strip() if title_el is not None else "Untitled article"

        author_names: list[str] = []
        for author in node.findall(".//Article/AuthorList/Author"):
            last = (author.findtext("LastName") or "").strip()
            initials = (author.findtext("Initials") or "").strip()
            collective = (author.findtext("CollectiveName") or "").strip()
            if last:
                author_names.append(f"{last} {initials}".strip())
            elif collective:
                author_names.append(collective)
        if len(author_names) > 4:
            authors = ", ".join(author_names[:4]) + ", et al."
        else:
            authors = ", ".join(author_names) or "Authors not listed"

        year = (
            node.findtext(".//Journal/JournalIssue/PubDate/Year")
            or node.findtext(".//Article/ArticleDate/Year")
            or ""
        ).strip()
        if not year:
            medline_date = (node.findtext(".//Journal/JournalIssue/PubDate/MedlineDate") or "").strip()
            year = medline_date[:4] if len(medline_date) >= 4 else "N/A"

        journal = (node.findtext(".//Journal/Title") or "").strip()

        abstract_parts: list[str] = []
        for ab in node.findall(".//Article/Abstract/AbstractText"):
            label = (ab.attrib.get("Label") or "").strip()
            txt = "".join(ab.itertext()).strip()
            if txt:
                abstract_parts.append(f"{label}: {txt}" if label else txt)
        abstract = " ".join(abstract_parts)

        pmc_id = ""
        for aid in node.findall(".//PubmedData/ArticleIdList/ArticleId"):
            if aid.attrib.get("IdType") == "pmc" and (aid.text or "").strip():
                pmc_id = aid.text.strip()
                break

        articles.append(
            PubMedArticle(
                pmid=pmid,
                title=title,
                authors=authors,
                year=year,
                journal=journal,
                abstract=abstract,
                pmc_id=pmc_id,
            )
        )
    return articles


async def search_pubmed(
    query: str,
    *,
    max_results: int = 5,
    open_access_only: bool = True,
    api_key: str = "",
    email: str = "",
    timeout: float = 15.0,
) -> list[PubMedArticle]:
    """Search PubMed and return articles with titles, authors, year, and abstracts."""
    term = query.strip()
    if not term:
        return []
    if open_access_only:
        term = f"({term}) AND free full text[filter]"

    common_params: dict[str, str] = {"tool": "research-education-hub-bot"}
    if api_key:
        common_params["api_key"] = api_key
    if email:
        common_params["email"] = email

    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
        search_resp = await client.get(
            ESEARCH_URL,
            params={
                **common_params,
                "db": "pubmed",
                "term": term,
                "retmax": str(max(1, min(max_results, 10))),
                "retmode": "json",
                "sort": "relevance",
            },
        )
        search_resp.raise_for_status()
        id_list = search_resp.json().get("esearchresult", {}).get("idlist", [])
        if not id_list:
            return []

        fetch_resp = await client.get(
            EFETCH_URL,
            params={
                **common_params,
                "db": "pubmed",
                "id": ",".join(id_list),
                "retmode": "xml",
            },
        )
        fetch_resp.raise_for_status()
        return parse_pubmed_xml(fetch_resp.text)
