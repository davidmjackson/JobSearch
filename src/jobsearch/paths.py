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
