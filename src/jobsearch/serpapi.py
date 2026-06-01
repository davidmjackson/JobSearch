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
