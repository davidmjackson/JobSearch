import json
from pathlib import Path
from jobsearch import store, paths


def test_paths_derives_locations(tmp_path):
    p = paths.for_base(str(tmp_path))
    assert p["master"] == tmp_path / "data" / "master.json"
    assert p["usage"] == tmp_path / "usage.json"
    assert p["raw_dir"] == tmp_path / "data" / "raw"
    assert p["base"] == tmp_path
    assert p["data"] == tmp_path / "data"


def test_load_master_missing_returns_empty(tmp_path):
    assert store.load_master(str(tmp_path)) == []


def test_save_then_load_master_roundtrips(tmp_path):
    jobs = [{"key": "a|b|c", "title": "SM"}]
    store.save_master(str(tmp_path), jobs)
    assert store.load_master(str(tmp_path)) == jobs


def test_load_usage_missing_returns_empty(tmp_path):
    assert store.load_usage(str(tmp_path)) == {}


def test_save_then_load_usage_roundtrips(tmp_path):
    store.save_usage(str(tmp_path), {"2026-06": 5})
    assert store.load_usage(str(tmp_path)) == {"2026-06": 5}


def test_save_raw_writes_timestamped_file(tmp_path):
    path = store.save_raw(str(tmp_path), "2026-06-01T0900", {"jobs_results": []})
    assert Path(path).exists()
    assert json.loads(Path(path).read_text()) == {"jobs_results": []}
    assert Path(path).parent == tmp_path / "data" / "raw"
