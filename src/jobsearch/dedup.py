"""Stable dedup key + merge of incoming jobs into the master list."""
import re

_REVIEW_DEFAULTS = {"status": "new", "score": None, "score_notes": None}


def _norm(text):
    text = (text or "").lower()
    text = re.sub(r"[-_]", " ", text)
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
