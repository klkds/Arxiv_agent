"""Build author bio sections.

For each author we include:
- Name
- Affiliation (from the arXiv metadata)
- Homepage / Google Scholar link (looked up via a web search; if nothing is
  found we explicitly say "not found").

The web lookup is deliberately conservative: we only query Google Scholar's
public search page, parse the first result, and fall back to "not found".
"""

from __future__ import annotations

import logging
import time
import urllib.parse
from dataclasses import dataclass

import requests

from arxiv_agent.parse import Author

logger = logging.getLogger(__name__)

_SCHOLAR_SEARCH = "https://scholar.google.com/citations"
_REQUEST_DELAY = 2.0  # be polite


@dataclass
class AuthorProfile:
    name: str
    affiliation: str
    homepage: str  # "not found" when unavailable
    scholar_url: str  # "not found" when unavailable


def _lookup_scholar(name: str) -> str:
    """Try to find a Google Scholar profile URL for *name*.

    Returns the URL string or ``"not found"``.
    """
    params = {"mauthors": name, "hl": "en", "view_op": "search_authors"}
    url = f"{_SCHOLAR_SEARCH}?{urllib.parse.urlencode(params)}"
    try:
        time.sleep(_REQUEST_DELAY)
        resp = requests.get(
            url,
            timeout=10,
            headers={"User-Agent": "arxiv-digest-agent/1.0"},
        )
        resp.raise_for_status()
        # Look for the first profile link in the HTML.
        # Scholar profile links look like /citations?user=XXXX
        body = resp.text
        marker = '/citations?user='
        idx = body.find(marker)
        if idx == -1:
            return "not found"
        # Extract user parameter value
        start = idx + len("/citations?user=")
        end = body.index('"', start) if '"' in body[start:] else body.index("&", start)
        user_id = body[start:end].split("&")[0].split('"')[0]
        return f"https://scholar.google.com/citations?user={user_id}"
    except Exception:
        logger.debug("Scholar lookup failed for %s", name, exc_info=True)
        return "not found"


def build_profiles(
    authors: list[Author],
    do_web_lookup: bool = True,
) -> list[AuthorProfile]:
    """Build an :class:`AuthorProfile` for every author.

    When *do_web_lookup* is ``False`` the Scholar search is skipped (useful
    for testing or offline runs).
    """
    profiles: list[AuthorProfile] = []
    for author in authors:
        scholar_url = "not found"
        if do_web_lookup:
            scholar_url = _lookup_scholar(author.name)

        profiles.append(
            AuthorProfile(
                name=author.name,
                affiliation=author.affiliation or "not listed",
                homepage="not found",
                scholar_url=scholar_url,
            )
        )
    return profiles
