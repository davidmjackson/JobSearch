# Job Search MCP Server Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a small "dumb" Python MCP server that searches Google Jobs via SerpApi on demand, dedupes against history, guards a 250/month API budget, and saves results to OneDrive files for the Claude Desktop "Job Search" project to score against the CV.

**Architecture:** Pure, independently-testable core modules (usage math, dedup, SerpApi parsing, file store, config) composed by a thin `service` layer. A `server` module wraps the service in four MCP tools via the official `mcp` SDK (`FastMCP`). The SerpApi key is passed via the `SERPAPI_KEY` environment variable, never written to disk or git.

**Tech Stack:** Python 3.12, `mcp` SDK (FastMCP), `requests`, `pytest`. Data persisted as JSON under `C:\Users\User\OneDrive\Files\01 - Career\JobSearch\`.

---

## File Structure

```
jobsearch/
  src/jobsearch/
    __init__.py
    config.py        # load config.json -> Config (titles, location, base_dir, cap)
    paths.py         # resolve base_dir into concrete file paths
    serpapi.py       # fetch(title,location,key) [HTTP] + parse_jobs(resp) [pure]
    dedup.py         # make_key(job) + merge(master, incoming, today)
    usage.py         # month-keyed budget math (pure)
    store.py         # all JSON disk IO (master, raw dumps, usage)
    service.py       # orchestration: run_job_search/get_new_jobs/save_review/get_usage
    server.py        # FastMCP wiring of the 4 tools
  tests/
    fixtures/serpapi_sample.json
    test_usage.py
    test_dedup.py
    test_serpapi.py
    test_store.py
    test_config.py
    test_service.py
  config.example.json
  requirements.txt
  pytest.ini
  README.md
```

Design rationale: every file has one responsibility. All disk IO is isolated in `store.py`; all network IO is isolated in `serpapi.fetch`. Everything else is pure and unit-tested without mocks. `service.py` is tested with a temp dir and a monkeypatched `serpapi.fetch`. `server.py` is thin glue (smoke-tested manually).

---

## Task 0: Environment & scaffold

**Files:**
- Create: `requirements.txt`, `pytest.ini`, `config.example.json`, `src/jobsearch/__init__.py`, `tests/__init__.py`

- [ ] **Step 1: Install the system venv/pip package (USER runs this)**

This needs sudo, so the user runs it in their terminal:

```bash
sudo apt install -y python3.12-venv
```

Expected: installs `ensurepip` so `python3 -m venv` can bootstrap pip.

- [ ] **Step 2: Create the virtualenv**

Run: `cd /var/www/jobsearch && python3 -m venv .venv`
Expected: `.venv/bin/pip` exists. (`.venv/` is already in `.gitignore`.)

- [ ] **Step 3: Write `requirements.txt`**

```
mcp>=1.2.0
requests>=2.31.0
pytest>=8.0.0
```

- [ ] **Step 4: Install dependencies**

Run: `/var/www/jobsearch/.venv/bin/pip install -r requirements.txt`
Expected: `mcp`, `requests`, `pytest` install without error.

- [ ] **Step 5: Write `pytest.ini`**

```ini
[pytest]
pythonpath = src
testpaths = tests
```

- [ ] **Step 6: Create package markers**

Create `src/jobsearch/__init__.py` containing:

```python
"""Job Search MCP server: dumb search + dedupe + budget guard."""
```

Create empty `tests/__init__.py` (empty file).

- [ ] **Step 7: Write `config.example.json`**

```json
{
  "base_dir": "/mnt/c/Users/User/OneDrive/Files/01 - Career/JobSearch",
  "location": "United Kingdom",
  "monthly_cap": 250,
  "titles": [
    "Senior Delivery Manager",
    "Delivery Manager",
    "Senior Scrum Master",
    "Scrum Master",
    "Agile Project Manager"
  ]
}
```

- [ ] **Step 8: Verify pytest runs (no tests yet)**

Run: `/var/www/jobsearch/.venv/bin/pytest -q`
Expected: "no tests ran" exit 5 — confirms pytest + pythonpath wiring works.

- [ ] **Step 9: Commit**

```bash
git add requirements.txt pytest.ini config.example.json src/jobsearch/__init__.py tests/__init__.py
git commit -m "chore: scaffold jobsearch package and tooling"
```

---

## Task 1: Usage / budget math (`usage.py`)

Pure functions, no IO. A usage record is `{"YYYY-MM": int}`.

**Files:**
- Create: `src/jobsearch/usage.py`
- Test: `tests/test_usage.py`

- [ ] **Step 1: Write the failing tests**

```python
from jobsearch import usage


def test_remaining_for_empty_record():
    assert usage.remaining({}, "2026-06", cap=250) == 250


def test_remaining_subtracts_used():
    assert usage.remaining({"2026-06": 40}, "2026-06", cap=250) == 210


def test_remaining_isolates_by_month():
    rec = {"2026-05": 200}
    assert usage.remaining(rec, "2026-06", cap=250) == 250


def test_can_spend_true_when_within_cap():
    assert usage.can_spend({"2026-06": 245}, "2026-06", n=5, cap=250) is True


def test_can_spend_false_when_over_cap():
    assert usage.can_spend({"2026-06": 246}, "2026-06", n=5, cap=250) is False


def test_record_spend_adds_to_month():
    rec = usage.record_spend({"2026-06": 10}, "2026-06", n=5)
    assert rec["2026-06"] == 15


def test_record_spend_does_not_mutate_input():
    original = {"2026-06": 10}
    usage.record_spend(original, "2026-06", n=5)
    assert original == {"2026-06": 10}
```

- [ ] **Step 2: Run to verify failure**

Run: `/var/www/jobsearch/.venv/bin/pytest tests/test_usage.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'jobsearch.usage'`

- [ ] **Step 3: Implement `usage.py`**

```python
"""Month-keyed API budget math. Pure functions, no IO."""


def remaining(record, month, cap):
    used = record.get(month, 0)
    return cap - used


def can_spend(record, month, n, cap):
    return remaining(record, month, cap) - n >= 0


def record_spend(record, month, n):
    updated = dict(record)
    updated[month] = updated.get(month, 0) + n
    return updated
```

- [ ] **Step 4: Run to verify pass**

Run: `/var/www/jobsearch/.venv/bin/pytest tests/test_usage.py -q`
Expected: 7 passed.

- [ ] **Step 5: Commit**

```bash
git add src/jobsearch/usage.py tests/test_usage.py
git commit -m "feat: add monthly budget math"
```

---

## Task 2: Dedup & merge (`dedup.py`)

`make_key` normalises a job into a stable dedup key. `merge` folds incoming jobs into the master list, updating `last_seen` on repeats and preserving any existing review fields.

**Files:**
- Create: `src/jobsearch/dedup.py`
- Test: `tests/test_dedup.py`

- [ ] **Step 1: Write the failing tests**

```python
from jobsearch import dedup


def job(title, company, location, **extra):
    base = {"title": title, "company": company, "location": location}
    base.update(extra)
    return base


def test_make_key_normalises_case_and_spacing():
    a = dedup.make_key(job("Scrum  Master", "BAE Systems", "Warton, UK"))
    b = dedup.make_key(job("scrum master", "bae systems", "warton, uk"))
    assert a == b


def test_make_key_strips_punctuation():
    k = dedup.make_key(job("Scrum-Master!", "B.A.E.", "Warton"))
    assert k == "scrum master|bae|warton"


def test_merge_adds_new_job_with_seen_dates():
    master, new = dedup.merge([], [job("SM", "ACME", "London")], today="2026-06-01")
    assert new == 1
    assert master[0]["first_seen"] == "2026-06-01"
    assert master[0]["last_seen"] == "2026-06-01"
    assert master[0]["status"] == "new"
    assert master[0]["score"] is None


def test_merge_updates_last_seen_on_repeat():
    existing = {**job("SM", "ACME", "London"),
                "key": dedup.make_key(job("SM", "ACME", "London")),
                "first_seen": "2026-06-01", "last_seen": "2026-06-01",
                "status": "interested", "score": 8, "score_notes": "good"}
    master, new = dedup.merge([existing], [job("SM", "ACME", "London")],
                              today="2026-06-03")
    assert new == 0
    assert len(master) == 1
    assert master[0]["last_seen"] == "2026-06-03"
    assert master[0]["first_seen"] == "2026-06-01"
    # review fields preserved on repeat
    assert master[0]["status"] == "interested"
    assert master[0]["score"] == 8


def test_merge_dedupes_within_one_batch():
    batch = [job("SM", "ACME", "London"), job("sm", "acme", "london")]
    master, new = dedup.merge([], batch, today="2026-06-01")
    assert len(master) == 1
    assert new == 1
```

- [ ] **Step 2: Run to verify failure**

Run: `/var/www/jobsearch/.venv/bin/pytest tests/test_dedup.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'jobsearch.dedup'`

- [ ] **Step 3: Implement `dedup.py`**

```python
"""Stable dedup key + merge of incoming jobs into the master list."""
import re

_REVIEW_DEFAULTS = {"status": "new", "score": None, "score_notes": None}


def _norm(text):
    text = (text or "").lower()
    text = re.sub(r"[^a-z0-9\s]", "", text)
    return re.sub(r"\s+", " ", text).strip()


def make_key(job):
    return "|".join(_norm(job.get(field, ""))
                    for field in ("title", "company", "location"))


def merge(master, incoming, today):
    by_key = {j["key"]: j for j in master}
    new_count = 0
    for raw in incoming:
        key = make_key(raw)
        if key in by_key:
            by_key[key]["last_seen"] = today
            continue
        record = dict(raw)
        record["key"] = key
        record["first_seen"] = today
        record["last_seen"] = today
        for field, default in _REVIEW_DEFAULTS.items():
            record.setdefault(field, default)
        by_key[key] = record
        master.append(record)
        new_count += 1
    return master, new_count
```

- [ ] **Step 4: Run to verify pass**

Run: `/var/www/jobsearch/.venv/bin/pytest tests/test_dedup.py -q`
Expected: 5 passed.

- [ ] **Step 5: Commit**

```bash
git add src/jobsearch/dedup.py tests/test_dedup.py
git commit -m "feat: add dedup key and merge logic"
```

---

## Task 3: SerpApi response parsing (`serpapi.py` — pure part)

`parse_jobs` turns a raw SerpApi `google_jobs` response into our flat job dicts. This is the riskiest external contract, so it is tested against a saved fixture.

**Files:**
- Create: `tests/fixtures/serpapi_sample.json`
- Create: `src/jobsearch/serpapi.py` (parse function only in this task)
- Test: `tests/test_serpapi.py`

- [ ] **Step 1: Write the fixture `tests/fixtures/serpapi_sample.json`**

```json
{
  "search_metadata": {"status": "Success"},
  "jobs_results": [
    {
      "title": "Senior Scrum Master",
      "company_name": "BAE Systems",
      "location": "Warton, United Kingdom",
      "via": "via LinkedIn",
      "description": "Lead agile delivery for Data Foundations.",
      "extensions": ["3 days ago", "Full-time", "Work from home"],
      "detected_extensions": {
        "posted_at": "3 days ago",
        "schedule_type": "Full-time",
        "work_from_home": true
      },
      "job_id": "eyJqb2JfdGl0bGUi",
      "apply_options": [
        {"title": "LinkedIn", "link": "https://linkedin.com/jobs/123"},
        {"title": "Indeed", "link": "https://indeed.com/jobs/123"}
      ]
    },
    {
      "title": "Delivery Manager",
      "company_name": "Scottish Government",
      "location": "Edinburgh, United Kingdom",
      "via": "via Civil Service Jobs",
      "description": "Delivery Manager for Social Security Programme.",
      "detected_extensions": {"posted_at": "1 day ago"},
      "share_link": "https://google.com/search?q=delivery+manager"
    }
  ]
}
```

- [ ] **Step 2: Write the failing tests**

```python
import json
from pathlib import Path
from jobsearch import serpapi

FIXTURE = Path(__file__).parent / "fixtures" / "serpapi_sample.json"


def load():
    return json.loads(FIXTURE.read_text())


def test_parse_returns_one_record_per_result():
    jobs = serpapi.parse_jobs(load())
    assert len(jobs) == 2


def test_parse_maps_core_fields():
    job = serpapi.parse_jobs(load())[0]
    assert job["title"] == "Senior Scrum Master"
    assert job["company"] == "BAE Systems"
    assert job["location"] == "Warton, United Kingdom"
    assert job["description"] == "Lead agile delivery for Data Foundations."


def test_parse_strips_via_prefix():
    assert serpapi.parse_jobs(load())[0]["via"] == "LinkedIn"


def test_parse_extracts_posted_and_remote():
    job = serpapi.parse_jobs(load())[0]
    assert job["posted"] == "3 days ago"
    assert job["remote"] is True


def test_parse_prefers_first_apply_option_link():
    assert serpapi.parse_jobs(load())[0]["apply_link"] == "https://linkedin.com/jobs/123"


def test_parse_falls_back_to_share_link():
    job = serpapi.parse_jobs(load())[1]
    assert job["apply_link"] == "https://google.com/search?q=delivery+manager"
    assert job["remote"] is False


def test_parse_empty_results_returns_empty_list():
    assert serpapi.parse_jobs({"jobs_results": []}) == []
    assert serpapi.parse_jobs({}) == []
```

- [ ] **Step 3: Run to verify failure**

Run: `/var/www/jobsearch/.venv/bin/pytest tests/test_serpapi.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'jobsearch.serpapi'`

- [ ] **Step 4: Implement `parse_jobs` in `serpapi.py`**

```python
"""SerpApi google_jobs access: parse_jobs (pure) + fetch (HTTP)."""


def _apply_link(result):
    options = result.get("apply_options") or []
    if options and options[0].get("link"):
        return options[0]["link"]
    return result.get("share_link", "")


def parse_jobs(response):
    jobs = []
    for result in response.get("jobs_results", []):
        detected = result.get("detected_extensions") or {}
        via = result.get("via", "")
        jobs.append({
            "title": result.get("title", ""),
            "company": result.get("company_name", ""),
            "location": result.get("location", ""),
            "remote": bool(detected.get("work_from_home", False)),
            "via": via[4:] if via.startswith("via ") else via,
            "posted": detected.get("posted_at", ""),
            "apply_link": _apply_link(result),
            "description": result.get("description", ""),
        })
    return jobs
```

- [ ] **Step 5: Run to verify pass**

Run: `/var/www/jobsearch/.venv/bin/pytest tests/test_serpapi.py -q`
Expected: 7 passed.

- [ ] **Step 6: Commit**

```bash
git add src/jobsearch/serpapi.py tests/test_serpapi.py tests/fixtures/serpapi_sample.json
git commit -m "feat: parse SerpApi google_jobs responses"
```

---

## Task 4: SerpApi fetch (HTTP) + search_titles wrapper

Thin network layer. `fetch` does one HTTP call; `search_titles` loops titles and aggregates parsed jobs. Tested with a monkeypatched `fetch` so no real network/budget is used.

**Files:**
- Modify: `src/jobsearch/serpapi.py` (add `fetch` and `search_titles`)
- Test: `tests/test_serpapi.py` (add cases)

- [ ] **Step 1: Add failing tests to `tests/test_serpapi.py`**

```python
def test_search_titles_aggregates_and_counts_calls(monkeypatch):
    calls = []

    def fake_fetch(title, location, api_key):
        calls.append((title, location, api_key))
        return load()  # 2 jobs each

    monkeypatch.setattr(serpapi, "fetch", fake_fetch)
    jobs, api_calls = serpapi.search_titles(
        ["Scrum Master", "Delivery Manager"], "United Kingdom", "KEY")
    assert api_calls == 2
    assert len(jobs) == 4
    assert calls[0] == ("Scrum Master", "United Kingdom", "KEY")
```

- [ ] **Step 2: Run to verify failure**

Run: `/var/www/jobsearch/.venv/bin/pytest tests/test_serpapi.py::test_search_titles_aggregates_and_counts_calls -q`
Expected: FAIL — `AttributeError: module 'jobsearch.serpapi' has no attribute 'search_titles'`

- [ ] **Step 3: Add `fetch` and `search_titles` to `serpapi.py`**

Add to the top of the file:

```python
import requests

_ENDPOINT = "https://serpapi.com/search.json"
```

Add at the end of the file:

```python
def fetch(title, location, api_key):
    params = {
        "engine": "google_jobs",
        "q": title,
        "location": location,
        "api_key": api_key,
    }
    response = requests.get(_ENDPOINT, params=params, timeout=30)
    response.raise_for_status()
    return response.json()


def search_titles(titles, location, api_key):
    all_jobs = []
    api_calls = 0
    for title in titles:
        response = fetch(title, location, api_key)
        api_calls += 1
        all_jobs.extend(parse_jobs(response))
    return all_jobs, api_calls
```

- [ ] **Step 4: Run to verify pass**

Run: `/var/www/jobsearch/.venv/bin/pytest tests/test_serpapi.py -q`
Expected: 8 passed.

- [ ] **Step 5: Commit**

```bash
git add src/jobsearch/serpapi.py tests/test_serpapi.py
git commit -m "feat: add SerpApi fetch and multi-title search"
```

---

## Task 5: Paths + file store (`paths.py`, `store.py`)

`paths.py` derives concrete file locations from a base dir. `store.py` does all JSON disk IO and keeps output files locally present.

**Files:**
- Create: `src/jobsearch/paths.py`
- Create: `src/jobsearch/store.py`
- Test: `tests/test_store.py`

- [ ] **Step 1: Write the failing tests**

```python
import json
from pathlib import Path
from jobsearch import store, paths


def test_paths_derives_locations(tmp_path):
    p = paths.for_base(str(tmp_path))
    assert p["master"] == tmp_path / "data" / "master.json"
    assert p["usage"] == tmp_path / "usage.json"
    assert p["raw_dir"] == tmp_path / "data" / "raw"


def test_load_master_missing_returns_empty(tmp_path):
    assert store.load_master(str(tmp_path)) == []


def test_save_then_load_master_roundtrips(tmp_path):
    jobs = [{"key": "a|b|c", "title": "SM"}]
    store.save_master(str(tmp_path), jobs)
    assert store.load_master(str(tmp_path)) == jobs


def test_load_usage_missing_returns_empty(tmp_path):
    assert store.load_usage(str(tmp_path)) == {}


def test_save_then_load_usage_roundtrips(tmp_path):
    store.save_usage(str(tmp_path), {"2026-06": 5})
    assert store.load_usage(str(tmp_path)) == {"2026-06": 5}


def test_save_raw_writes_timestamped_file(tmp_path):
    path = store.save_raw(str(tmp_path), "2026-06-01T0900", {"jobs_results": []})
    assert Path(path).exists()
    assert json.loads(Path(path).read_text()) == {"jobs_results": []}
    assert Path(path).parent == tmp_path / "data" / "raw"
```

- [ ] **Step 2: Run to verify failure**

Run: `/var/www/jobsearch/.venv/bin/pytest tests/test_store.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'jobsearch.paths'`

- [ ] **Step 3: Implement `paths.py`**

```python
"""Derive concrete file paths from a base directory."""
from pathlib import Path


def for_base(base_dir):
    base = Path(base_dir)
    data = base / "data"
    return {
        "base": base,
        "data": data,
        "raw_dir": data / "raw",
        "master": data / "master.json",
        "usage": base / "usage.json",
    }
```

- [ ] **Step 4: Implement `store.py`**

```python
"""All JSON disk IO for the job store."""
import json
from jobsearch import paths


def _read_json(path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False),
                    encoding="utf-8")


def load_master(base_dir):
    return _read_json(paths.for_base(base_dir)["master"], [])


def save_master(base_dir, jobs):
    _write_json(paths.for_base(base_dir)["master"], jobs)


def load_usage(base_dir):
    return _read_json(paths.for_base(base_dir)["usage"], {})


def save_usage(base_dir, record):
    _write_json(paths.for_base(base_dir)["usage"], record)


def save_raw(base_dir, stamp, response):
    path = paths.for_base(base_dir)["raw_dir"] / f"{stamp}.json"
    _write_json(path, response)
    return str(path)
```

- [ ] **Step 5: Run to verify pass**

Run: `/var/www/jobsearch/.venv/bin/pytest tests/test_store.py -q`
Expected: 6 passed.

- [ ] **Step 6: Commit**

```bash
git add src/jobsearch/paths.py src/jobsearch/store.py tests/test_store.py
git commit -m "feat: add path resolution and JSON file store"
```

---

## Task 6: Config loader (`config.py`)

Loads `config.json` and resolves the SerpApi key from the `SERPAPI_KEY` env var. The key is never stored in the config file.

**Files:**
- Create: `src/jobsearch/config.py`
- Test: `tests/test_config.py`

- [ ] **Step 1: Write the failing tests**

```python
import json
import pytest
from jobsearch import config


def write_config(tmp_path, data):
    path = tmp_path / "config.json"
    path.write_text(json.dumps(data))
    return str(path)


def valid_data(tmp_path):
    return {
        "base_dir": str(tmp_path / "store"),
        "location": "United Kingdom",
        "monthly_cap": 250,
        "titles": ["Scrum Master", "Delivery Manager"],
    }


def test_load_reads_fields(tmp_path, monkeypatch):
    monkeypatch.setenv("SERPAPI_KEY", "secret")
    path = write_config(tmp_path, valid_data(tmp_path))
    cfg = config.load(path)
    assert cfg["titles"] == ["Scrum Master", "Delivery Manager"]
    assert cfg["location"] == "United Kingdom"
    assert cfg["monthly_cap"] == 250
    assert cfg["api_key"] == "secret"


def test_load_missing_key_raises(tmp_path, monkeypatch):
    monkeypatch.delenv("SERPAPI_KEY", raising=False)
    path = write_config(tmp_path, valid_data(tmp_path))
    with pytest.raises(RuntimeError, match="SERPAPI_KEY"):
        config.load(path)


def test_load_missing_titles_raises(tmp_path, monkeypatch):
    monkeypatch.setenv("SERPAPI_KEY", "secret")
    data = valid_data(tmp_path)
    data["titles"] = []
    path = write_config(tmp_path, data)
    with pytest.raises(ValueError, match="titles"):
        config.load(path)
```

- [ ] **Step 2: Run to verify failure**

Run: `/var/www/jobsearch/.venv/bin/pytest tests/test_config.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'jobsearch.config'`

- [ ] **Step 3: Implement `config.py`**

```python
"""Load config.json and resolve the SerpApi key from the environment."""
import json
import os


def load(path):
    data = json.loads(open(path, encoding="utf-8").read())
    if not data.get("titles"):
        raise ValueError("config 'titles' must be a non-empty list")
    api_key = os.environ.get("SERPAPI_KEY")
    if not api_key:
        raise RuntimeError("SERPAPI_KEY environment variable is not set")
    return {
        "base_dir": data["base_dir"],
        "location": data.get("location", "United Kingdom"),
        "monthly_cap": data.get("monthly_cap", 250),
        "titles": data["titles"],
        "api_key": api_key,
    }
```

- [ ] **Step 4: Run to verify pass**

Run: `/var/www/jobsearch/.venv/bin/pytest tests/test_config.py -q`
Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add src/jobsearch/config.py tests/test_config.py
git commit -m "feat: add config loader with env-based API key"
```

---

## Task 7: Service orchestration (`service.py`)

Composes everything into the four operations the MCP tools expose. Tested with a temp store and a monkeypatched `serpapi.search_titles` — no real network, no real budget spent. A fixed `today`/`stamp` is injected so tests are deterministic (no `Date.now`-style nondeterminism).

**Files:**
- Create: `src/jobsearch/service.py`
- Test: `tests/test_service.py`

- [ ] **Step 1: Write the failing tests**

```python
import json
import pytest
from jobsearch import service, serpapi, store, config


@pytest.fixture
def cfg(tmp_path, monkeypatch):
    monkeypatch.setenv("SERPAPI_KEY", "secret")
    data = {
        "base_dir": str(tmp_path / "store"),
        "location": "United Kingdom",
        "monthly_cap": 250,
        "titles": ["Scrum Master", "Delivery Manager"],
    }
    path = tmp_path / "config.json"
    path.write_text(json.dumps(data))
    return config.load(str(path))


def fake_search(jobs, calls):
    def _inner(titles, location, api_key):
        return jobs, calls
    return _inner


def test_run_job_search_saves_new_jobs_and_spends_budget(cfg, monkeypatch):
    jobs = [{"title": "Scrum Master", "company": "ACME", "location": "London"}]
    monkeypatch.setattr(serpapi, "search_titles", fake_search(jobs, 2))
    result = service.run_job_search(cfg, today="2026-06-01", stamp="2026-06-01T0900")
    assert result["new"] == 1
    assert result["total"] == 1
    assert result["api_calls_used"] == 2
    assert result["budget_remaining"] == 248
    assert store.load_usage(cfg["base_dir"]) == {"2026-06": 2}
    assert len(store.load_master(cfg["base_dir"])) == 1


def test_run_job_search_refuses_when_over_budget(cfg, monkeypatch):
    store.save_usage(cfg["base_dir"], {"2026-06": 249})
    spent = {"called": False}

    def guarded(titles, location, api_key):
        spent["called"] = True
        return [], 2

    monkeypatch.setattr(serpapi, "search_titles", guarded)
    result = service.run_job_search(cfg, today="2026-06-01", stamp="s")
    assert result["refused"] is True
    assert "budget" in result["message"].lower()
    assert spent["called"] is False  # no API call made
    assert store.load_usage(cfg["base_dir"]) == {"2026-06": 249}


def test_get_new_jobs_returns_only_new_status(cfg):
    store.save_master(cfg["base_dir"], [
        {"key": "a", "title": "SM", "status": "new"},
        {"key": "b", "title": "DM", "status": "applied"},
    ])
    new = service.get_new_jobs(cfg)
    assert [j["key"] for j in new] == ["a"]


def test_save_review_updates_fields_by_key(cfg):
    store.save_master(cfg["base_dir"], [
        {"key": "a", "title": "SM", "status": "new", "score": None,
         "score_notes": None},
    ])
    updated = service.save_review(cfg, [
        {"key": "a", "score": 9, "score_notes": "Strong fit",
         "status": "interested"},
    ])
    assert updated == 1
    job = store.load_master(cfg["base_dir"])[0]
    assert job["score"] == 9
    assert job["score_notes"] == "Strong fit"
    assert job["status"] == "interested"


def test_get_usage_reports_month(cfg):
    store.save_usage(cfg["base_dir"], {"2026-06": 40})
    info = service.get_usage(cfg, month="2026-06")
    assert info["used"] == 40
    assert info["cap"] == 250
    assert info["remaining"] == 210
```

- [ ] **Step 2: Run to verify failure**

Run: `/var/www/jobsearch/.venv/bin/pytest tests/test_service.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'jobsearch.service'`

- [ ] **Step 3: Implement `service.py`**

```python
"""Orchestration layer: the four operations the MCP tools expose."""
from jobsearch import serpapi, dedup, usage, store

LOW_BUDGET_THRESHOLD = 25


def run_job_search(cfg, today, stamp):
    month = today[:7]
    record = store.load_usage(cfg["base_dir"])
    needed = len(cfg["titles"])
    if not usage.can_spend(record, month, needed, cfg["monthly_cap"]):
        left = usage.remaining(record, month, cfg["monthly_cap"])
        return {
            "refused": True,
            "message": f"Refused: search needs {needed} calls but only "
                       f"{left} left in this month's budget.",
        }

    jobs, api_calls = serpapi.search_titles(
        cfg["titles"], cfg["location"], cfg["api_key"])

    master = store.load_master(cfg["base_dir"])
    master, new_count = dedup.merge(master, jobs, today)
    store.save_master(cfg["base_dir"], master)

    record = usage.record_spend(record, month, api_calls)
    store.save_usage(cfg["base_dir"], record)
    store.save_raw(cfg["base_dir"], stamp, {"jobs": jobs})

    remaining = usage.remaining(record, month, cfg["monthly_cap"])
    result = {
        "refused": False,
        "new": new_count,
        "total": len(master),
        "api_calls_used": api_calls,
        "budget_remaining": remaining,
    }
    if remaining < LOW_BUDGET_THRESHOLD:
        result["warning"] = f"Low budget: {remaining} searches left this month."
    return result


def get_new_jobs(cfg):
    return [j for j in store.load_master(cfg["base_dir"])
            if j.get("status") == "new"]


def save_review(cfg, reviews):
    master = store.load_master(cfg["base_dir"])
    by_key = {j["key"]: j for j in master}
    updated = 0
    for review in reviews:
        job = by_key.get(review["key"])
        if not job:
            continue
        for field in ("score", "score_notes", "status"):
            if field in review:
                job[field] = review[field]
        updated += 1
    store.save_master(cfg["base_dir"], master)
    return updated


def get_usage(cfg, month):
    record = store.load_usage(cfg["base_dir"])
    return {
        "month": month,
        "used": record.get(month, 0),
        "cap": cfg["monthly_cap"],
        "remaining": usage.remaining(record, month, cfg["monthly_cap"]),
    }
```

- [ ] **Step 4: Run to verify pass**

Run: `/var/www/jobsearch/.venv/bin/pytest tests/test_service.py -q`
Expected: 5 passed.

- [ ] **Step 5: Run the full suite**

Run: `/var/www/jobsearch/.venv/bin/pytest -q`
Expected: 34 passed (7+5+8+6+3+5).

- [ ] **Step 6: Commit**

```bash
git add src/jobsearch/service.py tests/test_service.py
git commit -m "feat: add service orchestration layer"
```

---

## Task 8: MCP server (`server.py`)

Thin FastMCP wrapper. Each tool resolves "now" from the real clock (the only place nondeterminism is allowed) and delegates to `service`. Smoke-tested by import + manual run, since the logic is already covered by `test_service.py`.

**Files:**
- Create: `src/jobsearch/server.py`
- Modify: `config.example.json` is already present (used at runtime)

- [ ] **Step 1: Implement `server.py`**

```python
"""MCP server exposing the job-search tools via FastMCP."""
import os
from datetime import datetime, timezone

from mcp.server.fastmcp import FastMCP
from jobsearch import config, service

_CONFIG_PATH = os.environ.get("JOBSEARCH_CONFIG", "config.json")
_cfg = config.load(_CONFIG_PATH)

mcp = FastMCP("jobsearch")


def _now():
    now = datetime.now(timezone.utc)
    return now.strftime("%Y-%m-%d"), now.strftime("%Y-%m-%dT%H%M")


@mcp.tool()
def run_job_search() -> dict:
    """Run all configured Google Jobs title searches, dedupe against history,
    save results, and report how many new jobs were found and budget remaining.
    Refuses if it would exceed the monthly SerpApi cap."""
    today, stamp = _now()
    return service.run_job_search(_cfg, today=today, stamp=stamp)


@mcp.tool()
def get_new_jobs() -> list:
    """Return jobs with status 'new' for scoring against the CV."""
    return service.get_new_jobs(_cfg)


@mcp.tool()
def save_review(reviews: list) -> dict:
    """Persist scores/notes/status for jobs. Each review item needs a 'key'
    plus any of: score (int), score_notes (str), status (str)."""
    return {"updated": service.save_review(_cfg, reviews)}


@mcp.tool()
def get_usage() -> dict:
    """Report SerpApi calls used this month vs the cap."""
    today, _ = _now()
    return service.get_usage(_cfg, month=today[:7])


if __name__ == "__main__":
    mcp.run()
```

- [ ] **Step 2: Smoke-test the import and tool registration**

Run:
```bash
cd /var/www/jobsearch && SERPAPI_KEY=dummy JOBSEARCH_CONFIG=config.example.json \
  .venv/bin/python -c "from jobsearch import server; print(sorted(t.name for t in __import__('asyncio').run(server.mcp.list_tools())))"
```
Expected: `['get_new_jobs', 'get_usage', 'run_job_search', 'save_review']`

- [ ] **Step 3: Commit**

```bash
git add src/jobsearch/server.py
git commit -m "feat: add FastMCP server with four job-search tools"
```

---

## Task 9: Real-API smoke test + live config

Confirms the SerpApi contract against one real call (uses 1 of the 250 budget). Requires the user's real key.

**Files:**
- Create: `config.json` (gitignored — copy of example with real base_dir)

- [ ] **Step 1: Add `config.json` to `.gitignore`**

Append `config.json` to `/var/www/jobsearch/.gitignore` and commit:

```bash
echo "config.json" >> .gitignore
git add .gitignore
git commit -m "chore: ignore live config.json"
```

- [ ] **Step 2: Create the live `config.json`**

Copy `config.example.json` to `config.json` (base_dir already points at the OneDrive JobSearch folder).

Run: `cp config.example.json config.json`

- [ ] **Step 3: One real search (USER provides key)**

Run (user supplies their real key in place of `REALKEY`):
```bash
cd /var/www/jobsearch && SERPAPI_KEY=REALKEY .venv/bin/python -c "from jobsearch import serpapi; r=serpapi.fetch('Scrum Master','United Kingdom',__import__('os').environ['SERPAPI_KEY']); print(len(r.get('jobs_results',[])), 'results'); print(serpapi.parse_jobs(r)[0] if r.get('jobs_results') else 'NONE')"
```
Expected: prints a count > 0 and a well-formed job dict. If `parse_jobs` returns blank `via`/`posted`/`apply_link`, capture the raw shape and adjust `parse_jobs` + fixture (re-run Task 3 tests).

- [ ] **Step 4: Verify the OneDrive base dir is reachable and pinned**

Run: `ls -la "/mnt/c/Users/User/OneDrive/Files/01 - Career/" && mkdir -p "/mnt/c/Users/User/OneDrive/Files/01 - Career/JobSearch"`
Expected: directory exists/created. Advise user to right-click the `JobSearch` folder in Windows → "Always keep on this device" so output files never become online-only placeholders.

- [ ] **Step 5: Commit any parser adjustments**

```bash
git add -A
git commit -m "test: confirm SerpApi contract against live response"
```

---

## Task 10: Wire into Claude Desktop + docs

**Files:**
- Create: `README.md`
- Provide (not committed): Claude Desktop config snippet + project-instructions snippet

- [ ] **Step 1: Write `README.md`**

Include: what it is, the four tools, how to run tests (`.venv/bin/pytest -q`), how the budget guard works, the OneDrive location, and that the API key comes from `SERPAPI_KEY`.

- [ ] **Step 2: Produce the Claude Desktop config snippet**

For `%APPDATA%\Claude\claude_desktop_config.json` on Windows (launches the WSL server over stdio; replace `REALKEY`):

```json
{
  "mcpServers": {
    "jobsearch": {
      "command": "wsl.exe",
      "args": ["-e", "/var/www/jobsearch/.venv/bin/python", "-m", "jobsearch.server"],
      "env": {
        "SERPAPI_KEY": "REALKEY",
        "JOBSEARCH_CONFIG": "/var/www/jobsearch/config.json",
        "PYTHONPATH": "/var/www/jobsearch/src"
      }
    }
  }
}
```

Note: `wsl.exe` passes the `env` block through to the Linux process. Verify after restarting Claude Desktop that the `jobsearch` tools appear.

- [ ] **Step 3: Produce the project-instructions snippet for the Claude Desktop "Job Search" project**

```
When I ask for new jobs:
1. Call run_job_search. Report new count and budget_remaining; stop and warn
   if it refused (budget) or returned a low-budget warning.
2. Call get_new_jobs. For each, score 0-10 against my CV (CV39). Reward
   Delivery Manager / Scrum Master / agile-delivery fit, public-sector /
   defence / cyber context, and SC-clearance relevance. Detect roles disguised
   under other titles (e.g. "Agile Project Manager") from the description.
3. Show me the top 5 with score + one-line reasons.
4. Call save_review to persist score, score_notes and status for everything
   you scored (status "reviewed", or "interested" for the top picks).
```

- [ ] **Step 4: Commit**

```bash
git add README.md
git commit -m "docs: add README and Claude Desktop integration notes"
```

---

## Self-Review Notes

**Spec coverage check:**
- SerpApi search per title → Task 4 (`search_titles`). ✓
- Dedupe vs history → Task 2 (`merge`). ✓
- Save to JSON on OneDrive → Task 5 (`store`) + Task 9 (base dir). ✓
- 250/month budget guard + warn → Task 1 (`usage`) + Task 7 (`run_job_search` refusal + low-budget warning). ✓
- Four MCP tools (run_job_search, get_new_jobs, save_review, get_usage) → Task 8. ✓
- Key never in git → Task 6 (env var) + Task 9 (gitignore). ✓
- Claude Desktop trigger via wsl.exe → Task 10 config snippet. ✓
- Scoring stays in Claude Desktop project → Task 10 instructions snippet (no scoring code in repo). ✓
- Notion / scheduling explicitly out of v1 → not implemented. ✓

**Type consistency check:** Job dicts use `title/company/location/remote/via/posted/apply_link/description` from `parse_jobs` (Task 3); `merge` (Task 2) adds `key/first_seen/last_seen/status/score/score_notes`; `service`/`save_review` read/write exactly those review fields; `usage` record is `{month: int}` throughout. Consistent across tasks. ✓
