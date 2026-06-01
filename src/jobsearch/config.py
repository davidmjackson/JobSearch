"""Load config.json and resolve the SerpApi key from the environment."""
import json
import os


def load(path):
    data = json.loads(open(path, encoding="utf-8").read())
    if not data.get("titles"):
        raise ValueError("config 'titles' must be a non-empty list")
    api_key = os.environ.get("SERPAPI_KEY")
    if not api_key:
        raise RuntimeError("SERPAPI_KEY environment variable is not set")
    return {
        "base_dir": data["base_dir"],
        "location": data.get("location", "United Kingdom"),
        "monthly_cap": data.get("monthly_cap", 250),
        "titles": data["titles"],
        "api_key": api_key,
    }
