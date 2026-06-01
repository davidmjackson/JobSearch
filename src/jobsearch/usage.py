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
