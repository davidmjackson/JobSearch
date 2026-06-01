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
