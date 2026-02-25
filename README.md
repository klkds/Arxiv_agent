# arxiv-digest-agent

Automatically fetch new arXiv papers for a set of keywords, generate structured Markdown summaries, and build a browsable index.

## Requirements

- Python 3.10+
- Internet access (arXiv API + optional Google Scholar lookup)

## Setup

```bash
# Clone the repo
git clone <repo-url> && cd Arxiv_agent

# Create a virtual environment (recommended)
python -m venv .venv
source .venv/bin/activate   # Linux / macOS
# .venv\Scripts\activate    # Windows

# Install dependencies
pip install -r requirements.txt
```

## Configuration

Edit `config.yaml` to control:

| Key                | Description                                 | Default |
|--------------------|---------------------------------------------|---------|
| `keywords`         | Search terms sent to arXiv                  | diffusion, world model, embodied, VLA, planning, video diffusion |
| `categories`       | arXiv category filters (empty = all)        | cs.CV, cs.AI, cs.LG, cs.RO |
| `max_papers_per_day` | Cap on results per run                    | 50      |
| `data_dir`         | Where JSONL data files are saved            | `data`  |
| `output_dir`       | Where Markdown output is written            | `out`   |

## Usage

```bash
# Fetch papers from the last 24 hours (default)
python -m arxiv_agent.run --since 1d

# Fetch papers from the last 12 hours
python -m arxiv_agent.run --since 12h

# Fetch papers since a specific date
python -m arxiv_agent.run --since 2024-01-15

# Skip author web lookups (faster / offline)
python -m arxiv_agent.run --since 1d --no-web-lookup

# Enable debug logging
python -m arxiv_agent.run --since 1d -v
```

## Output

- **`data/<date>.jsonl`** — raw paper records (one JSON object per line)
- **`out/papers/<arxiv_id>.md`** — per-paper Markdown card with:
  1. TL;DR (3 bullets)
  2. Structured Summary (Problem / Key idea / Method / Experiments / Limitations)
  3. My Thoughts template (why it matters / weak points / reproducibility / connection to diffusion+world-modeling / next experiment)
  4. Author Bio (affiliation + Scholar link)
- **`out/index.md`** — table of all fetched papers with category tags

## Project Structure

```
arxiv_agent/
  __init__.py          # package marker
  __main__.py          # python -m entry point
  fetch.py             # arXiv API queries
  parse.py             # Atom XML parsing
  summarize.py         # TL;DR & structured summary generation
  author_profile.py    # author bio / Scholar lookup
  render.py            # Markdown card & index rendering
  run.py               # CLI orchestration
config.yaml            # runtime configuration
data/                  # JSONL output (gitignored contents)
out/                   # Markdown output (gitignored contents)
```
