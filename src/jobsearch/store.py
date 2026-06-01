"""All JSON disk IO for the job store."""
import json
from jobsearch import paths


def _read_json(path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False),
                    encoding="utf-8")


def load_master(base_dir):
    return _read_json(paths.for_base(base_dir)["master"], [])


def save_master(base_dir, jobs):
    _write_json(paths.for_base(base_dir)["master"], jobs)


def load_usage(base_dir):
    return _read_json(paths.for_base(base_dir)["usage"], {})


def save_usage(base_dir, record):
    _write_json(paths.for_base(base_dir)["usage"], record)


def save_raw(base_dir, stamp, response):
    path = paths.for_base(base_dir)["raw_dir"] / f"{stamp}.json"
    _write_json(path, response)
    return str(path)
