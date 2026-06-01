# Job Search MCP Server

A small "dumb" [MCP](https://modelcontextprotocol.io) server that searches
Google Jobs via [SerpApi](https://serpapi.com/) on demand, de-duplicates against
everything seen before, guards a monthly API budget, and saves results to JSON
files. The "smart" half — scoring jobs against a CV and recommending the best
matches — lives in a **Claude Desktop project**, which calls this server's tools.

This server never scores jobs. It just searches, dedupes, and stores.

## What it does

- Runs one SerpApi `google_jobs` search per configured job title.
- Merges results into a canonical `master.json`, de-duplicating by a normalised
  `title|company|location` key. Repeat sightings update `last_seen`; existing
  review fields (score/notes/status) are preserved.
- Tracks API usage per calendar month and **refuses** a search that would exceed
  the monthly cap (default 250). Warns when fewer than 25 calls remain.
- Exposes four tools for the Claude Desktop project to call.

## The four tools

| Tool | Purpose |
|---|---|
| `run_job_search` | Run all configured title searches, dedupe, save. Returns `{new, total, api_calls_used, budget_remaining}` (or `{refused, message}` if over budget). |
| `get_new_jobs` | Return jobs with `status: "new"` for scoring against the CV. |
| `save_review` | Persist `score` / `score_notes` / `status` per job (by `key`). |
| `get_usage` | Report API calls used this month vs the cap. |

## Layout

```
src/jobsearch/
  config.py   # load config.json + resolve SERPAPI_KEY
  paths.py    # derive file paths from base_dir
  serpapi.py  # fetch (HTTP) + parse_jobs (pure)
  dedup.py    # make_key + merge
  usage.py    # monthly budget math
  store.py    # all JSON disk IO
  service.py  # orchestration (the 4 operations)
  server.py   # FastMCP wiring
```

Data is written to the `base_dir` set in `config.json`:

```
<base_dir>/
  data/master.json        # canonical deduped job list
  data/raw/<stamp>.json   # raw dump per run (audit trail)
  usage.json              # API calls used per month
```

## Configuration

Copy `config.example.json` to `config.json` (gitignored) and edit `base_dir`,
`titles`, `location`, `monthly_cap` as needed.

The **SerpApi key is never stored in config or git**. Put it in a gitignored
`.env` at the project root:

```
SERPAPI_KEY=your_key_here
```

The server loads `.env` automatically at startup.

## Setup

```
sudo apt install -y python3.12-venv      # one-time, provides venv/pip
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Running the tests

```
.venv/bin/pytest -q
```

## Connecting from Claude Desktop (Windows + WSL)

Claude Desktop runs on Windows and launches this server inside WSL over stdio.
Add this to `%APPDATA%\Claude\claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "jobsearch": {
      "command": "wsl.exe",
      "args": [
        "-e", "bash", "-c",
        "PYTHONPATH=/var/www/jobsearch/src /var/www/jobsearch/.venv/bin/python -m jobsearch.server"
      ]
    }
  }
}
```

Notes:
- **No secrets in this file.** The key lives only in the WSL `.env`; the server
  reads it itself. (Windows->WSL does not propagate environment variables, so
  passing the key via an `env` block would not reach the Linux process.)
- `bash -c` is used **without** `-l`/`-i` so no shell banner pollutes the stdio
  JSON-RPC stream.
- Restart Claude Desktop after editing the config. The `jobsearch` tools should
  then appear in your Job Search project.

## The Claude Desktop project instructions

Add this to your Claude Desktop "Job Search" project so it knows how to drive the
tools and score against your CV:

```
When I ask for new jobs:
1. Call run_job_search. Report the new count and budget_remaining. If it
   returned "refused" (over budget) or a low-budget warning, tell me and stop.
2. Call get_new_jobs. For each, score 0-10 against my CV. Reward Delivery
   Manager / Scrum Master / agile-delivery fit, public-sector / defence / cyber
   context, and SC-clearance relevance. Detect roles disguised under other
   titles (e.g. "Agile Project Manager") by reading the description, not just
   the title.
3. Show me the top 5 with score + a one-line reason each.
4. Call save_review to persist score, score_notes and status for everything you
   scored (status "reviewed", or "interested" for the top picks).
```

## Budget

SerpApi's free tier allows 250 searches/month. Each run spends one call per
title (5 titles by default), so a default run costs 5 calls — roughly 50 runs a
month. The server enforces the cap and will refuse rather than overspend.
