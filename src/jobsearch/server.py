"""MCP server exposing the job-search tools via FastMCP."""
import os
from datetime import datetime, timezone

from mcp.server.fastmcp import FastMCP
from jobsearch import config, service

_CONFIG_PATH = os.environ.get("JOBSEARCH_CONFIG", "config.json")
_cfg = config.load(_CONFIG_PATH)

mcp = FastMCP("jobsearch")


def _now():
    now = datetime.now(timezone.utc)
    return now.strftime("%Y-%m-%d"), now.strftime("%Y-%m-%dT%H%M")


@mcp.tool()
def run_job_search() -> dict:
    """Run all configured Google Jobs title searches, dedupe against history,
    save results, and report how many new jobs were found and budget remaining.
    Refuses if it would exceed the monthly SerpApi cap."""
    today, stamp = _now()
    return service.run_job_search(_cfg, today=today, stamp=stamp)


@mcp.tool()
def get_new_jobs() -> list:
    """Return jobs with status 'new' for scoring against the CV."""
    return service.get_new_jobs(_cfg)


@mcp.tool()
def save_review(reviews: list) -> dict:
    """Persist scores/notes/status for jobs. Each review item needs a 'key'
    plus any of: score (int), score_notes (str), status (str)."""
    return {"updated": service.save_review(_cfg, reviews)}


@mcp.tool()
def get_usage() -> dict:
    """Report SerpApi calls used this month vs the cap."""
    today, _ = _now()
    return service.get_usage(_cfg, month=today[:7])


if __name__ == "__main__":
    mcp.run()
