"""Parse arXiv Atom feed XML into structured paper records."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime, timezone

ATOM_NS = "{http://www.w3.org/2005/Atom}"
ARXIV_NS = "{http://arxiv.org/schemas/atom}"


@dataclass
class Author:
    name: str
    affiliation: str = ""


@dataclass
class Paper:
    arxiv_id: str
    title: str
    abstract: str
    authors: list[Author] = field(default_factory=list)
    categories: list[str] = field(default_factory=list)
    published: str = ""
    updated: str = ""
    pdf_url: str = ""
    abs_url: str = ""


def _text(element: ET.Element | None) -> str:
    if element is None:
        return ""
    return (element.text or "").strip()


def _extract_arxiv_id(id_text: str) -> str:
    """Extract the bare arXiv ID from the full URL.

    Example: 'http://arxiv.org/abs/2401.12345v1' -> '2401.12345'
    """
    raw = id_text.rsplit("/", 1)[-1]
    # Strip version suffix like v1, v2
    if "v" in raw:
        raw = raw[: raw.rindex("v")]
    return raw


def parse_feed(xml_text: str) -> list[Paper]:
    """Parse arXiv Atom XML and return a list of Paper objects."""
    root = ET.fromstring(xml_text)
    papers: list[Paper] = []

    for entry in root.findall(f"{ATOM_NS}entry"):
        id_text = _text(entry.find(f"{ATOM_NS}id"))
        if not id_text:
            continue

        arxiv_id = _extract_arxiv_id(id_text)

        # Title: collapse whitespace
        title = " ".join(_text(entry.find(f"{ATOM_NS}title")).split())

        abstract = " ".join(_text(entry.find(f"{ATOM_NS}summary")).split())

        # Authors + affiliations
        authors: list[Author] = []
        for author_el in entry.findall(f"{ATOM_NS}author"):
            name = _text(author_el.find(f"{ATOM_NS}name"))
            affiliation = _text(author_el.find(f"{ARXIV_NS}affiliation"))
            if name:
                authors.append(Author(name=name, affiliation=affiliation))

        # Categories
        categories: list[str] = []
        for cat_el in entry.findall(f"{ARXIV_NS}primary_category"):
            term = cat_el.get("term", "")
            if term:
                categories.append(term)
        for cat_el in entry.findall(f"{ATOM_NS}category"):
            term = cat_el.get("term", "")
            if term and term not in categories:
                categories.append(term)

        published = _text(entry.find(f"{ATOM_NS}published"))
        updated = _text(entry.find(f"{ATOM_NS}updated"))

        # Links
        pdf_url = ""
        abs_url = id_text
        for link_el in entry.findall(f"{ATOM_NS}link"):
            if link_el.get("title") == "pdf":
                pdf_url = link_el.get("href", "")

        papers.append(
            Paper(
                arxiv_id=arxiv_id,
                title=title,
                abstract=abstract,
                authors=authors,
                categories=categories,
                published=published,
                updated=updated,
                pdf_url=pdf_url,
                abs_url=abs_url,
            )
        )

    return papers


def filter_since(papers: list[Paper], since: datetime) -> list[Paper]:
    """Keep only papers published on or after *since* (UTC)."""
    result: list[Paper] = []
    for p in papers:
        if not p.published:
            continue
        # arXiv timestamps look like 2024-01-15T18:00:00Z
        pub = datetime.fromisoformat(p.published.replace("Z", "+00:00"))
        if pub >= since:
            result.append(p)
    return result
