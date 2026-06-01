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
