# Job Search MCP Server — Design

**Date:** 2026-06-01
**Author:** David Jackson (with Claude)
**Status:** Approved design, pre-implementation

## Problem

David is an active job seeker (Senior Delivery Manager / Senior Scrum Master,
Newcastle UK, SC cleared, public-sector/defence/cyber background). He has a
"Job Search" project in the Claude Desktop (Windows) app that holds his CV
(`davidjacksonCV39.docx`) and acts as the intelligent half — scoring and
recommending roles.

He has a SerpApi key (Google Jobs, free up to **250 searches/month**). He wants
a "dumb" service that runs searches on demand, saves results, removes duplicates
seen in previous searches, and hands the results to the Claude Desktop project,
which scores them for relevance against his CV.

## Goals

- A small, reliable service that searches Google Jobs via SerpApi and saves results.
- De-duplicate against everything seen in prior runs.
- Never exceed the 250/month API budget; warn as it approaches the cap.
- Let the Claude Desktop project **trigger a search** and **read results** as tools.
- Keep the intelligent work (CV scoring, disguised-role detection, recommendation)
  in the Claude Desktop project, not in this service.

## Non-Goals (explicitly out of v1)

- **No scheduling / cron.** Searches are on-demand only.
- **No Notion integration.** Local files only in v1 (Notion is a phase-2 add-on).
- **No automated applying** or cover-letter generation.
- This service does **not** score jobs. Scoring lives in the Claude Desktop project.

## Architecture

Two halves connected by shared files on OneDrive:

```
"DUMB" half (this project)              "SMART" half (already exists)
MCP server: jobsearch          files    Claude Desktop "Job Search" project
- calls SerpApi               ───────▶  - holds CV39
- dedupes vs history          OneDrive  - scores jobs vs CV
- saves to JSON               JobSearch  - detects disguised roles
- guards the 250/mo budget    ◀───────  - recommends + writes review back
```

- The MCP server is the only thing built here.
- The Claude Desktop project is unchanged except for new project instructions
  (a scoring snippet) and the new tools/data it can now reach.

### Where it runs

- Python 3 MCP server, developed and run in **WSL**.
- Launched by Claude Desktop on Windows via `wsl.exe` (stdio transport).
- Fallback if the `wsl.exe` launch is fiddly: native Windows Python, same code.
- Data files written to:
  `C:\Users\User\OneDrive\Files\01 - Career\JobSearch\`
  (WSL path: `/mnt/c/Users/User/OneDrive/Files/01 - Career/JobSearch/`)
  — on the Windows disk, OneDrive-backed, phone-viewable, readable by both Claudes.
  Output files are kept locally present (not OneDrive online-only placeholders)
  so Claude Desktop's filesystem access can always read them.

## Data model

```
JobSearch/
  config.json        # titles, location, settings, SerpApi key reference
  data/
    master.json      # canonical deduped job list (the heart of the system)
    raw/2026-06-01T0900.json   # raw API dump per run (audit trail)
  usage.json         # API calls used this month vs 250 cap
```

A job record in `master.json`:

```json
{
  "key": "scrum-master|bae-systems|warton",
  "title": "Senior Scrum Master",
  "company": "BAE Systems",
  "location": "Warton, UK",
  "remote": true,
  "via": "LinkedIn",
  "posted": "3 days ago",
  "apply_link": "https://...",
  "description": "full job description text",
  "first_seen": "2026-06-01",
  "last_seen": "2026-06-03",
  "status": "new",
  "score": null,
  "score_notes": null
}
```

- `status` ∈ `new | reviewed | interested | applied | rejected`.
- `score` / `score_notes` are written back by the Claude Desktop project.

### Dedup key

Normalised `title|company|location` (lowercased, punctuation/whitespace
collapsed) — **not** Google's volatile `job_id`. A role re-appearing on a later
run updates `last_seen` and leaves an existing review intact, rather than
creating a duplicate.

## Search configuration

- **Titles (5 queries per run):**
  `Senior Delivery Manager`, `Delivery Manager`, `Senior Scrum Master`,
  `Scrum Master`, `Agile Project Manager`.
  (The 5th widens the net for roles "disguised" under PM-style titles; the real
  defence against disguised roles is the Claude Desktop project reading the
  description.)
- **Location:** `United Kingdom`, remote roles included.
- One SerpApi `google_jobs` call per title = **5 API calls per run**.
- All titles/location live in `config.json` so they can be edited without code changes.

## MCP tools (the interface)

| Tool | Behaviour |
|---|---|
| `run_job_search` | Runs all configured title searches → parses → dedupes vs `master.json` → saves raw dump + updates master + increments usage. Returns `{new, total, api_calls_used, budget_remaining}`. **Refuses to run if it would exceed the 250/month cap.** |
| `get_new_jobs` | Returns jobs with `status: new` (or unscored) for the Claude project to read and score. |
| `save_review` | Claude writes back `score`, `score_notes`, and/or `status` per job key. |
| `get_usage` | Reports API calls used this month vs the 250 cap and the reset date. |

## Budget guard

- `usage.json` holds a rolling monthly count keyed by `YYYY-MM`, reset at month boundary.
- `run_job_search` computes `calls_needed = len(titles)` and refuses if
  `used + calls_needed > 250`, returning a clear message instead of partial spend.
- Each successful run reports `budget_remaining`; a low-budget warning surfaces
  when remaining `< 25`.

## The smart side (Claude Desktop project)

Provided as a project-instructions snippet (not code in this repo):

> For each new job from `get_new_jobs`, score 0–10 against CV39. Reward:
> Delivery Manager / Scrum Master / agile-delivery fit, public-sector / defence /
> cyber context, and SC-clearance relevance. Detect roles disguised under other
> titles (e.g. "Agile Project Manager") from the description. Surface the top 5,
> then call `save_review` to persist scores, notes and status.

## Phase-2 (not now)

- `publish_shortlist` tool → push high-scoring jobs to a Notion board.
- Optional scheduled runs via Windows Task Scheduler.

## Stack & testing

- Python 3, official `mcp` SDK, `requests` for SerpApi (skip their SDK to keep
  dependencies minimal).
- TDD on the deterministic core that must be correct: SerpApi response parsing,
  dedup/merge logic, and the budget/usage math. The MCP wiring is thin glue on top.

## Risks / open notes

- SerpApi Google Jobs response shape must be confirmed against a real call early
  (parsing is the riskiest external dependency).
- OneDrive online-only eviction could hide output files from Claude Desktop —
  mitigate by writing files locally and (optionally) marking the folder
  "Always keep on this device".
- `wsl.exe` launch path/env quirks — native Windows Python is the documented fallback.
