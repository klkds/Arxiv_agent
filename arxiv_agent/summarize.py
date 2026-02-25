"""Generate structured summaries for arXiv papers.

This module produces summaries from the paper abstract without requiring an
LLM.  The output follows a fixed template so that downstream rendering is
consistent.  An LLM-backed summarizer can be swapped in later by replacing
the functions here.
"""

from __future__ import annotations

from arxiv_agent.parse import Paper


def _first_n_sentences(text: str, n: int = 3) -> list[str]:
    """Return the first *n* sentences of *text*."""
    import re

    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    return [s.strip() for s in sentences[:n] if s.strip()]


def tldr(paper: Paper) -> list[str]:
    """Return up to 3 bullet-point sentences summarising the paper."""
    return _first_n_sentences(paper.abstract, 3)


def structured_summary(paper: Paper) -> dict[str, str]:
    """Return a dict with keys Problem, Key idea, Method, Experiments,
    Limitations.  Values are extracted heuristically from the abstract."""
    abstract = paper.abstract

    return {
        "Problem": _first_n_sentences(abstract, 1)[0] if abstract else "",
        "Key idea": (
            _first_n_sentences(abstract, 2)[1]
            if len(_first_n_sentences(abstract, 2)) > 1
            else ""
        ),
        "Method": (
            _first_n_sentences(abstract, 3)[2]
            if len(_first_n_sentences(abstract, 3)) > 2
            else ""
        ),
        "Experiments": "See paper for experimental details.",
        "Limitations": "See paper for discussed limitations.",
    }


def thoughts_template(paper: Paper) -> dict[str, str]:
    """Return the *My Thoughts* template with placeholder prompts."""
    return {
        "Why it matters": "[TODO: why this paper is important]",
        "Weak points": "[TODO: potential weaknesses]",
        "Reproducibility": "[TODO: is code/data available?]",
        "Connection to diffusion + world-modeling": (
            "[TODO: how this relates to diffusion and world-modeling research]"
        ),
        "Next experiment": "[TODO: follow-up experiment ideas]",
    }
