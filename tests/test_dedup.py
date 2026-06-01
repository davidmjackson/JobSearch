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
    assert master[0]["status"] == "interested"
    assert master[0]["score"] == 8
    assert master[0]["score_notes"] == "good"


def test_merge_dedupes_within_one_batch():
    batch = [job("SM", "ACME", "London"), job("sm", "acme", "london")]
    master, new = dedup.merge([], batch, today="2026-06-01")
    assert len(master) == 1
    assert new == 1
