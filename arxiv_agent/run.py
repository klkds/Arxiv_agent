"""CLI entry-point for arxiv-digest-agent.

Usage::

    python -m arxiv_agent.run --since 1d
"""

from __future__ import annotations

import argparse
import json
import logging
import re
import sys
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml

from arxiv_agent.author_profile import build_profiles
from arxiv_agent.fetch import fetch_papers
from arxiv_agent.parse import Paper, filter_since, parse_feed
from arxiv_agent.render import render_index, write_paper_card

logger = logging.getLogger("arxiv_agent")


def _parse_since(value: str) -> datetime:
    """Parse a human-friendly duration string into a UTC datetime.

    Supported formats: ``1d`` (days), ``12h`` (hours), ``30m`` (minutes),
    or an ISO-8601 date like ``2024-01-15``.
    """
    m = re.fullmatch(r"(\d+)([dhm])", value.strip())
    if m:
        amount = int(m.group(1))
        unit = m.group(2)
        delta = {"d": timedelta(days=amount), "h": timedelta(hours=amount), "m": timedelta(minutes=amount)}[unit]
        return datetime.now(timezone.utc) - delta

    # Try ISO date
    return datetime.fromisoformat(value).replace(tzinfo=timezone.utc)


def _load_config(path: str = "config.yaml") -> dict:
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def _save_jsonl(papers: list[Paper], data_dir: str | Path) -> Path:
    """Append papers to ``data/<date>.jsonl``."""
    data_path = Path(data_dir)
    data_path.mkdir(parents=True, exist_ok=True)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    filepath = data_path / f"{today}.jsonl"

    with open(filepath, "a", encoding="utf-8") as fh:
        for paper in papers:
            record = asdict(paper)
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")

    return filepath


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="arxiv_agent",
        description="Fetch and digest new arXiv papers.",
    )
    parser.add_argument(
        "--since",
        default="1d",
        help='How far back to look. Examples: "1d", "12h", "2024-01-15". Default: 1d',
    )
    parser.add_argument(
        "--config",
        default="config.yaml",
        help="Path to config file. Default: config.yaml",
    )
    parser.add_argument(
        "--no-web-lookup",
        action="store_true",
        help="Skip author web lookups (faster, offline-friendly).",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable debug logging.",
    )
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    cfg = _load_config(args.config)
    keywords: list[str] = cfg.get("keywords", [])
    categories: list[str] = cfg.get("categories", [])
    max_papers: int = cfg.get("max_papers_per_day", 50)
    data_dir: str = cfg.get("data_dir", "data")
    output_dir: str = cfg.get("output_dir", "out")

    since = _parse_since(args.since)
    logger.info("Fetching papers since %s", since.isoformat())

    # 1. Fetch
    logger.info("Querying arXiv API ...")
    xml = fetch_papers(keywords, categories, max_results=max_papers)

    # 2. Parse & filter
    papers = parse_feed(xml)
    logger.info("Parsed %d entries from feed", len(papers))

    papers = filter_since(papers, since)
    logger.info("After date filter: %d papers", len(papers))

    if not papers:
        logger.info("No new papers found. Done.")
        return

    # 3. Save raw data
    jsonl_path = _save_jsonl(papers, data_dir)
    logger.info("Saved JSONL to %s", jsonl_path)

    # 4. Build cards
    do_lookup = not args.no_web_lookup
    for paper in papers:
        profiles = build_profiles(paper.authors, do_web_lookup=do_lookup)
        md_path = write_paper_card(paper, profiles, output_dir)
        logger.info("Wrote %s", md_path)

    # 5. Build index
    index_path = render_index(papers, output_dir)
    logger.info("Wrote index at %s", index_path)

    logger.info("Done. Processed %d papers.", len(papers))


if __name__ == "__main__":
    main()
