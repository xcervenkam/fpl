"""Offline tests for schema validation, safe snapshot publication and caching."""

import json
from urllib.error import HTTPError

import pandas as pd
import pytest

from fpl_lab.ingestion import fpl_api, snapshot
from fpl_lab.ingestion.normalize import normalize_snapshot


@pytest.fixture
def sample():
    bootstrap = {
        "elements": [{
            "id": 1, "web_name": "Example", "team": 1, "element_type": 1,
            "now_cost": 45, "status": "a", "expected_goals": "0.00",
            "expected_assists": "0.20", "chance_of_playing_next_round": None,
        }],
        "teams": [
            {"id": 1, "name": "Home", "short_name": "HOM"},
            {"id": 2, "name": "Away", "short_name": "AWY"},
        ],
        "events": [{
            "id": 1, "name": "GW1", "deadline_time": "2026-08-01T10:00:00Z",
            "finished": False, "data_checked": False,
        }],
        "element_types": [{"id": 1, "singular_name_short": "GKP"}],
    }
    fixtures = [{
        "id": 1, "event": None, "kickoff_time": None, "team_h": 1, "team_a": 2,
        "team_h_score": None, "team_a_score": None, "finished": False,
        "finished_provisional": False,
    }]
    return bootstrap, fixtures


def test_normalization_preserves_nulls_zero_and_integer_price(sample):
    tables = normalize_snapshot(*sample, "2026-27")
    player = tables["players"].iloc[0]
    assert player["now_cost"] == 45
    assert player["expected_goals"] == 0
    assert pd.isna(player["chance_of_playing_next_round"])
    assert pd.isna(tables["fixtures"].iloc[0]["event"])
    assert pd.isna(tables["fixtures"].iloc[0]["kickoff_time"])


@pytest.mark.parametrize(
    "problem",
    ["duplicate", "unknown_team", "invalid_number", "infinite_number", "naive_time", "bad_season"],
)
def test_invalid_snapshot_is_rejected(sample, problem):
    bootstrap, fixtures = sample
    season = "2026-27"
    if problem == "duplicate":
        bootstrap["elements"].append(dict(bootstrap["elements"][0]))
    elif problem == "unknown_team":
        fixtures[0]["team_a"] = 99
    elif problem == "invalid_number":
        bootstrap["elements"][0]["expected_goals"] = "not-a-number"
    elif problem == "infinite_number":
        bootstrap["elements"][0]["expected_goals"] = "inf"
    elif problem == "naive_time":
        fixtures[0]["kickoff_time"] = "2026-08-01T10:00:00"
    else:
        season = "2026-28"
    with pytest.raises(ValueError):
        normalize_snapshot(bootstrap, fixtures, season)


def test_published_snapshot_and_cache_are_separate_from_raw(tmp_path, sample, monkeypatch):
    bootstrap, fixtures = sample
    calls = []

    def fake_fetch(name):
        calls.append(name)
        body = bootstrap if name == "bootstrap" else fixtures
        return json.dumps(body).encode(), "2026-12-27T20:00:00+00:00"

    monkeypatch.setattr(snapshot, "fetch_json", fake_fetch)
    path, reused = snapshot.refresh_snapshot(tmp_path, "2026-27")
    assert not reused
    assert (tmp_path / "raw" / path.name / "bootstrap.json").exists()
    assert pd.read_parquet(path / "players.parquet").iloc[0]["now_cost"] == 45
    assert json.loads((path / "manifest.json").read_text())["row_counts"]["players"] == 1
    cached_path, reused = snapshot.refresh_snapshot(tmp_path, "2026-27")
    assert reused and cached_path == path and calls == ["bootstrap", "fixtures"]


def test_failed_validation_never_publishes_processed_snapshot(tmp_path, sample, monkeypatch):
    bootstrap, fixtures = sample
    fixtures[0]["team_a"] = 999
    monkeypatch.setattr(
        snapshot, "fetch_json",
        lambda name: (json.dumps(bootstrap if name == "bootstrap" else fixtures).encode(), "now"),
    )
    with pytest.raises(ValueError):
        snapshot.refresh_snapshot(tmp_path, "2026-27")
    assert not list((tmp_path / "processed").glob("*/manifest.json"))
    assert list((tmp_path / "raw").glob("*/fixtures.json"))


def test_stale_snapshot_is_not_used(tmp_path, sample, monkeypatch):
    bootstrap, fixtures = sample
    monkeypatch.setattr(
        snapshot, "fetch_json",
        lambda name: (json.dumps(bootstrap if name == "bootstrap" else fixtures).encode(), "now"),
    )
    path, _ = snapshot.refresh_snapshot(tmp_path, "2026-27")
    manifest_path = path / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["completed_at"] = "2020-01-01T00:00:00+00:00"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    assert snapshot.find_recent_snapshot(tmp_path / "processed", "2026-27", 60) is None


def test_http_retry_is_bounded(monkeypatch):
    calls = []

    def fail(*args, **kwargs):
        calls.append(1)
        raise HTTPError("https://example.test", 503, "unavailable", {}, None)

    monkeypatch.setattr(fpl_api, "urlopen", fail)
    monkeypatch.setattr(fpl_api.time, "sleep", lambda seconds: None)
    with pytest.raises(HTTPError):
        fpl_api.fetch_json("fixtures", attempts=3)
    assert len(calls) == 3
