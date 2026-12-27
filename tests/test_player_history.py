"""Offline regression tests for resumable player-history ingestion."""

import json
from datetime import UTC, datetime
from urllib.error import HTTPError

import pandas as pd
import pytest

from fpl_lab.ingestion import fpl_api
from fpl_lab.ingestion import player_history as history
from fpl_lab.ingestion.event_coverage import compare_event


def make_summary(player_id, fixture=1):
    row = {
        "element": player_id, "fixture": fixture, "round": 1, "opponent_team": 2,
        "was_home": True, "kickoff_time": "2026-08-01T10:00:00Z", "minutes": 60,
        "total_points": 2, "goals_scored": 0, "assists": 0, "clean_sheets": 0,
        "goals_conceded": 1, "saves": 0, "bonus": 0, "bps": 1, "expected_goals": "0.00",
        "expected_assists": "0.20", "expected_goals_conceded": "1.10",
    }
    return {"history": [row], "history_past": [], "fixtures": []}


@pytest.fixture
def baseline(tmp_path):
    base = tmp_path / "baseline"
    base.mkdir()
    (base / "manifest.json").write_text(json.dumps({"season": "2026-27", "snapshot_id": "s1"}))
    pd.DataFrame({"id": [1, 2]}).to_parquet(base / "players.parquet")
    pd.DataFrame({"id": [1], "team_h": [1], "team_a": [2]}).to_parquet(base / "fixtures.parquet")
    return base


def test_resume_preserves_completed_players(tmp_path, baseline, monkeypatch):
    run = history.create_run(tmp_path, baseline)
    called = []

    def interrupted(path, **kwargs):
        player = int(path.split("/")[1])
        called.append(player)
        if player == 2:
            raise OSError("temporary failure")
        return json.dumps(make_summary(player)).encode(), datetime.now(UTC).isoformat()

    monkeypatch.setattr(history, "fetch_path", interrupted)
    with pytest.raises(OSError):
        history.import_run(tmp_path, run, progress=lambda *args, **kwargs: None)
    assert history.read_valid_player(run, 1) is not None
    assert not list((tmp_path / "processed").rglob("manifest.json"))

    def recovered(path, **kwargs):
        player = int(path.split("/")[1])
        called.append(player)
        return json.dumps(make_summary(player)).encode(), datetime.now(UTC).isoformat()

    monkeypatch.setattr(history, "fetch_path", recovered)
    output = history.import_run(tmp_path, run, progress=lambda *args, **kwargs: None)
    assert called == [1, 2, 2]
    table = pd.read_parquet(output / "player_fixture.parquet")
    assert len(table) == 2 and list(table["team_at_fixture"]) == [1, 1]
    assert json.loads((output / "manifest.json").read_text())["players_complete"] == 2


def test_corrupt_checkpoint_is_not_reused(tmp_path, baseline, monkeypatch):
    run = history.create_run(tmp_path, baseline)
    payload = json.dumps(make_summary(1)).encode()
    (run / "1.json").write_bytes(payload)
    (run / "1.meta.json").write_text(json.dumps({
        "player_id": 1, "sha256": "wrong", "fetched_at": datetime.now(UTC).isoformat(),
    }))
    assert history.read_valid_player(run, 1) is None


def test_invalid_or_duplicate_fixture_is_rejected():
    payload = make_summary(1)
    payload["history"].append(dict(payload["history"][0]))
    with pytest.raises(ValueError, match="duplicate"):
        history.validate_payload(payload, 1)


def test_rejects_mismatched_player_and_naive_time():
    with pytest.raises(ValueError, match="mismatched"):
        history.validate_payload(make_summary(1), 2)
    payload = make_summary(1)
    payload["history"][0]["kickoff_time"] = "2026-08-01T10:00:00"
    with pytest.raises(ValueError, match="kickoff"):
        history.validate_payload(payload, 1)


def test_interval_rejects_unthrottled_import():
    with pytest.raises(ValueError):
        history.RateLimiter(0)


def test_rate_limiter_spaces_request_starts(monkeypatch):
    now = [10.0]
    waits = []

    def sleep(seconds):
        waits.append(seconds)
        now[0] += seconds

    monkeypatch.setattr(history.time, "monotonic", lambda: now[0])
    monkeypatch.setattr(history.time, "sleep", sleep)
    limiter = history.RateLimiter(1)
    limiter.wait()
    limiter.wait()
    assert waits == [1.0]


def test_missing_optional_expected_stats_stay_missing():
    payload = make_summary(1)
    payload["history"][0]["expected_goals"] = None
    del payload["history"][0]["expected_assists"]
    assert history.validate_payload(payload, 1)[0]["expected_goals"] is None


def test_rate_limit_stops_without_retry(monkeypatch):
    attempts = []

    def rate_limited(*args, **kwargs):
        attempts.append("request")
        raise HTTPError("https://example.test", 429, "rate limited", {}, None)

    monkeypatch.setattr(fpl_api, "urlopen", rate_limited)
    with pytest.raises(HTTPError):
        fpl_api.fetch_path("element-summary/1/", stop_on_rate_limit=True)
    assert attempts == ["request"]


def test_gameweek_comparison_sums_double_and_distinguishes_missing():
    first = make_summary(1, 1)["history"][0]
    second = make_summary(1, 2)["history"][0]
    frame = pd.DataFrame([first, second])
    for field in ("expected_goals", "expected_assists", "expected_goals_conceded"):
        frame[field] = pd.to_numeric(frame[field])
    stats = {
        "minutes": 120, "goals_scored": 0, "assists": 0, "total_points": 4,
        "bonus": 0, "expected_goals": 0, "expected_assists": 0.4,
        # expected_goals_conceded deliberately omitted
    }
    data = {"elements": [{"id": 1, "stats": stats, "explain": [
        {"fixture": 1, "stats": []}, {"fixture": 2, "stats": []},
    ]}]}
    result = compare_event(frame, 1, data)
    assert result["field_comparison"]["expected_assists"]["matched"] == 1
    assert result["field_comparison"]["expected_goals"]["matched"] == 1
    assert result["field_comparison"]["expected_goals_conceded"]["missing"] == 1
    assert result["fixture_set_comparison"]["matched"] == 1
