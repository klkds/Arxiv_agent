"""Fetch papers from the arXiv API (Atom feed)."""

from __future__ import annotations

import time
import urllib.parse
from typing import Any

import requests

ARXIV_API_URL = "http://export.arxiv.org/api/query"

# arXiv rate-limits to ~1 request every 3 seconds
_REQUEST_DELAY = 3.0


def build_query(keywords: list[str], categories: list[str]) -> str:
    """Build an arXiv API search query string.

    Combines keywords with OR and optionally restricts to given categories.
    """
    kw_parts = [f'all:"{kw}"' for kw in keywords]
    kw_query = " OR ".join(kw_parts)

    if not categories:
        return kw_query

    cat_parts = [f"cat:{cat}" for cat in categories]
    cat_query = " OR ".join(cat_parts)
    return f"({kw_query}) AND ({cat_query})"


def fetch_papers(
    keywords: list[str],
    categories: list[str],
    max_results: int = 50,
) -> str:
    """Fetch raw Atom XML from the arXiv API.

    Returns the response body as a string.
    """
    query = build_query(keywords, categories)
    params: dict[str, Any] = {
        "search_query": query,
        "start": 0,
        "max_results": max_results,
        "sortBy": "submittedDate",
        "sortOrder": "descending",
    }
    url = f"{ARXIV_API_URL}?{urllib.parse.urlencode(params)}"

    time.sleep(_REQUEST_DELAY)
    resp = requests.get(url, timeout=30)
    resp.raise_for_status()
    return resp.text
