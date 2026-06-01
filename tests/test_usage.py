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
