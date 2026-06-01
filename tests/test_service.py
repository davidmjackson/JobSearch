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
    assert spent["called"] is False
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


def test_run_job_search_warns_when_budget_low(cfg, monkeypatch):
    # Pre-spend 248 of 250; a search of 2 calls lands exactly at 0 remaining (<25)
    store.save_usage(cfg["base_dir"], {"2026-06": 248})
    monkeypatch.setattr(serpapi, "search_titles", fake_search([], 2))
    result = service.run_job_search(cfg, today="2026-06-01", stamp="s")
    assert result["budget_remaining"] == 0
    assert "warning" in result
    assert "0" in result["warning"]


def test_run_job_search_no_warning_when_budget_healthy(cfg, monkeypatch):
    monkeypatch.setattr(serpapi, "search_titles", fake_search([], 2))
    result = service.run_job_search(cfg, today="2026-06-01", stamp="s")
    assert result["budget_remaining"] == 248
    assert "warning" not in result
