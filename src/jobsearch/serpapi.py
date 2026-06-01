"""SerpApi google_jobs access: parse_jobs (pure) + fetch (HTTP)."""

import requests

_ENDPOINT = "https://serpapi.com/search.json"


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
