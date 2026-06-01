import json
import pytest
from jobsearch import config


def write_config(tmp_path, data):
    path = tmp_path / "config.json"
    path.write_text(json.dumps(data))
    return str(path)


def valid_data(tmp_path):
    return {
        "base_dir": str(tmp_path / "store"),
        "location": "United Kingdom",
        "monthly_cap": 250,
        "titles": ["Scrum Master", "Delivery Manager"],
    }


def test_load_reads_fields(tmp_path, monkeypatch):
    monkeypatch.setenv("SERPAPI_KEY", "secret")
    path = write_config(tmp_path, valid_data(tmp_path))
    cfg = config.load(path)
    assert cfg["titles"] == ["Scrum Master", "Delivery Manager"]
    assert cfg["location"] == "United Kingdom"
    assert cfg["monthly_cap"] == 250
    assert cfg["api_key"] == "secret"


def test_load_missing_key_raises(tmp_path, monkeypatch):
    monkeypatch.delenv("SERPAPI_KEY", raising=False)
    path = write_config(tmp_path, valid_data(tmp_path))
    with pytest.raises(RuntimeError, match="SERPAPI_KEY"):
        config.load(path)


def test_load_missing_titles_raises(tmp_path, monkeypatch):
    monkeypatch.setenv("SERPAPI_KEY", "secret")
    data = valid_data(tmp_path)
    data["titles"] = []
    path = write_config(tmp_path, data)
    with pytest.raises(ValueError, match="titles"):
        config.load(path)


def test_load_missing_base_dir_raises(tmp_path, monkeypatch):
    monkeypatch.setenv("SERPAPI_KEY", "secret")
    data = valid_data(tmp_path)
    del data["base_dir"]
    path = write_config(tmp_path, data)
    with pytest.raises(ValueError, match="base_dir"):
        config.load(path)
