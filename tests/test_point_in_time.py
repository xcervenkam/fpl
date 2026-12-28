"""Offline leakage, finalization and immutable-capture regression tests."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pandas as pd
import pytest

from fpl_lab.evaluation import archive
from fpl_lab.evaluation.policy import assess_cutoff, fpl_points_gate
from fpl_lab.ingestion import player_history, snapshot


@pytest.mark.parametrize(
    ("fixture_change", "event", "history_round", "reason"),
    [
        (
            {"finished": False},
            {"id": 1, "data_checked": True},
            1,
            "fixture_not_finished_or_unknown",
        ),
        ({"finished": None}, {"id": 1, "data_checked": True}, 1, "fixture_not_finished_or_unknown"),
        ({"team_h_score": None}, {"id": 1, "data_checked": True}, 1, "score_missing_or_invalid"),
        ({"team_h_score": -1}, {"id": 1, "data_checked": True}, 1, "score_missing_or_invalid"),
        ({"event": None}, None, 1, "event_missing_or_unknown"),
        ({}, {"id": 1, "data_checked": False}, 1, "event_not_checked_or_unknown"),
        ({}, {"id": 1, "data_checked": None}, 1, "event_not_checked_or_unknown"),
        (
            {},
            {"id": 1, "data_checked": True, "finished": False},
            1,
            "event_not_finished_or_unknown",
        ),
        ({}, {"id": 1, "data_checked": True}, 2, "history_event_mismatch"),
    ],
)
def test_finalization_rejects_unknown_or_inconsistent(fixture_change, event, history_round, reason):
    fixture = {"finished": True, "team_h_score": 0, "team_a_score": 0, "event": 1}
    fixture.update(fixture_change)
    assert fpl_points_gate(fixture, event, history_round) == (False, reason)


def test_finalization_accepts_checked_zero_score():
    fixture = {"finished": True, "team_h_score": 0, "team_a_score": 0, "event": 1}
    assert fpl_points_gate(fixture, {"id": 1, "data_checked": True, "finished": True}, 1) == (
        True,
        "eligible",
    )


def test_cutoff_requires_evidence_and_respects_corrections():
    kwargs = {
        "recorded_at": "2026-08-01T10:00:00Z",
        "source_deadline": "2026-08-01T11:00:00Z",
        "forecast_at": "2026-08-01T10:30:00Z",
    }
    assert (
        assess_cutoff(**kwargs, confirmed_deadline=None)[1] == "awaiting_checked_deadline_evidence"
    )
    assert assess_cutoff(**kwargs, confirmed_deadline="2026-08-01T11:00:00Z")[0]
    assert assess_cutoff(**kwargs, confirmed_deadline="2026-08-01T09:30:00Z")[1] == (
        "forecast_after_deadline"
    )
    kwargs["forecast_at"] = "2026-08-01T09:59:00Z"
    assert assess_cutoff(**kwargs, confirmed_deadline="2026-08-01T11:00:00Z")[1] == (
        "capture_after_effective_cutoff"
    )
    with pytest.raises(ValueError):
        assess_cutoff(**{**kwargs, "forecast_at": "2026-08-01T10:00:00"}, confirmed_deadline=None)


def test_capture_at_cutoff_is_allowed_but_later_capture_is_not():
    deadline = "2026-08-01T11:00:00Z"
    assert assess_cutoff(
        recorded_at=deadline,
        source_deadline=deadline,
        forecast_at=deadline,
        confirmed_deadline=deadline,
    )[0]
    assert not assess_cutoff(
        recorded_at="2026-08-01T11:00:00.000001Z",
        source_deadline=deadline,
        forecast_at=deadline,
        confirmed_deadline=deadline,
    )[0]


def build_capture(tmp_path, monkeypatch, checked=True, points=2):
    now = datetime.now(UTC)
    past = (now - timedelta(days=3)).isoformat()
    future = (now + timedelta(days=3)).isoformat()
    bootstrap = {
        "elements": [
            {
                "id": 1,
                "web_name": "Test",
                "team": 1,
                "element_type": 1,
                "now_cost": 45,
                "status": "a",
            }
        ],
        "teams": [
            {"id": 1, "name": "A", "short_name": "A"},
            {"id": 2, "name": "B", "short_name": "B"},
        ],
        "events": [
            {
                "id": 1,
                "name": "GW1",
                "deadline_time": past,
                "finished": True,
                "data_checked": checked,
            },
            {
                "id": 2,
                "name": "GW2",
                "deadline_time": future,
                "finished": False,
                "data_checked": False,
            },
        ],
        "element_types": [{"id": 1, "singular_name_short": "GKP"}],
    }
    fixtures = [
        {
            "id": 1,
            "event": 1,
            "kickoff_time": past,
            "team_h": 1,
            "team_a": 2,
            "team_h_score": 0,
            "team_a_score": 0,
            "finished": True,
            "finished_provisional": True,
        }
    ]

    def fake_fetch(name):
        return json.dumps(bootstrap if name == "bootstrap" else fixtures).encode(), datetime.now(
            UTC
        ).isoformat()

    monkeypatch.setattr(snapshot, "fetch_json", fake_fetch)
    base, _ = snapshot.refresh_snapshot(tmp_path, "2026-27", max_age_minutes=0)
    run = player_history.create_run(tmp_path, base)
    row = {
        "element": 1,
        "fixture": 1,
        "round": 1,
        "opponent_team": 2,
        "was_home": True,
        "kickoff_time": past,
        "minutes": 60,
        "total_points": points,
        "goals_scored": 0,
        "assists": 0,
        "clean_sheets": 1,
        "goals_conceded": 0,
        "saves": 0,
        "bonus": 0,
        "bps": 1,
        "expected_goals": "0",
        "expected_assists": "0",
        "expected_goals_conceded": "0",
    }

    def fake_history(path, **kwargs):
        payload = {"history": [row], "history_past": [], "fixtures": []}
        return json.dumps(payload).encode(), datetime.now(UTC).isoformat()

    monkeypatch.setattr(player_history, "fetch_path", fake_history)
    hist = player_history.import_run(tmp_path, run, progress=lambda *args, **kwargs: None)
    return archive.seal_capture(tmp_path, base, hist, 2)


def test_complete_capture_and_predeadline_candidate(tmp_path, monkeypatch):
    path = build_capture(tmp_path, monkeypatch)
    manifest, receipt = archive.verify_capture(path)
    assert manifest["players_expected"] == 1
    assert manifest["transformation_version"] == archive.TRANSFORMATION_VERSION
    assert manifest["label_policy_version"] == archive.LABEL_POLICY_VERSION
    result = archive.check_capture(path, datetime.now(UTC).isoformat())
    assert not result["eligible"] and result["reason"] == "awaiting_checked_deadline_evidence"
    meta, labels = archive.latest_labels([path], "2026-27", datetime.now(UTC).isoformat())
    assert meta["capture_id"] == manifest["capture_id"]
    assert len(labels) == 1 and labels.iloc[0]["points"] == 2
    with pytest.raises(ValueError, match="No complete label"):
        archive.latest_labels([path], "2026-27", "2020-01-01T00:00:00Z")
    assert receipt["recorded_at"]


def test_later_revision_does_not_change_earlier_view_or_backfill(tmp_path, monkeypatch):
    old = build_capture(tmp_path, monkeypatch, checked=True, points=2)
    old_time = archive.verify_capture(old)[1]["recorded_at"]
    revised = build_capture(tmp_path, monkeypatch, checked=True, points=5)
    revised_time = archive.verify_capture(revised)[1]["recorded_at"]
    new = build_capture(tmp_path, monkeypatch, checked=False, points=5)
    captures = [old, revised, new]
    meta, old_labels = archive.latest_labels(captures, "2026-27", old_time)
    assert meta["capture_id"] == old.name and old_labels.iloc[0]["points"] == 2
    meta, revised_labels = archive.latest_labels(captures, "2026-27", revised_time)
    assert meta["capture_id"] == revised.name and revised_labels.iloc[0]["points"] == 5
    meta, new_labels = archive.latest_labels(captures, "2026-27", datetime.now(UTC).isoformat())
    assert meta["capture_id"] == new.name and new_labels.empty and meta["ineligible_rows"] == 1


def test_capture_tampering_is_rejected(tmp_path, monkeypatch):
    path = build_capture(tmp_path, monkeypatch)
    with (path / "snapshot" / "players.parquet").open("ab") as handle:
        handle.write(b"changed")
    with pytest.raises(ValueError, match="content changed"):
        archive.verify_capture(path)


def test_incomplete_or_corrupt_history_is_not_published(tmp_path, monkeypatch):
    original = build_capture(tmp_path, monkeypatch)
    manifest, _ = archive.verify_capture(original)
    base = tmp_path / "processed" / manifest["snapshot_id"]
    history = tmp_path / "processed" / "player-history" / manifest["history_run_id"]
    metadata = tmp_path / "raw" / "player-history" / manifest["history_run_id"] / "1.meta.json"
    value = json.loads(metadata.read_text())
    value["sha256"] = "invalid"
    metadata.write_text(json.dumps(value), encoding="utf-8")
    with pytest.raises(ValueError, match="missing or corrupt"):
        archive.seal_capture(tmp_path, base, history, 2)
    completed = [
        p for p in (tmp_path / "processed" / "captures").iterdir() if (p / "receipt.json").exists()
    ]
    assert completed == [original]


def test_future_fixture_in_historical_payload_is_rejected(tmp_path, monkeypatch):
    original = build_capture(tmp_path, monkeypatch)
    manifest, _ = archive.verify_capture(original)
    base = tmp_path / "processed" / manifest["snapshot_id"]
    history = tmp_path / "processed" / "player-history" / manifest["history_run_id"]
    raw_dir = tmp_path / "raw" / "player-history" / manifest["history_run_id"]
    raw_path, meta_path = raw_dir / "1.json", raw_dir / "1.meta.json"
    payload = json.loads(raw_path.read_text())
    payload["history"][0]["kickoff_time"] = (datetime.now(UTC) + timedelta(days=1)).isoformat()
    raw_path.write_text(json.dumps(payload), encoding="utf-8")
    meta = json.loads(meta_path.read_text())
    meta["sha256"] = archive.file_hash(raw_path)
    meta_path.write_text(json.dumps(meta), encoding="utf-8")
    with pytest.raises(ValueError, match="future fixture"):
        archive.seal_capture(tmp_path, base, history, 2)


def test_fetch_start_after_completion_is_rejected(tmp_path, monkeypatch):
    capture = build_capture(tmp_path, monkeypatch)
    manifest, _ = archive.verify_capture(capture)
    base = tmp_path / "processed" / manifest["snapshot_id"]
    raw = tmp_path / "raw" / manifest["snapshot_id"]
    source_path = base / "manifest.json"
    source = json.loads(source_path.read_text())
    source["sources"]["bootstrap"]["fetch_started_at"] = (
        datetime.now(UTC) + timedelta(days=1)
    ).isoformat()
    source_path.write_text(json.dumps(source), encoding="utf-8")
    with pytest.raises(ValueError, match="fetch start is after completion"):
        archive._validate_snapshot(base, raw)


def test_corrupt_future_capture_does_not_change_earlier_label_view(tmp_path, monkeypatch):
    old = build_capture(tmp_path, monkeypatch, checked=True, points=2)
    old_time = archive.verify_capture(old)[1]["recorded_at"]
    future = build_capture(tmp_path, monkeypatch, checked=True, points=5)
    with (future / "labels.parquet").open("ab") as handle:
        handle.write(b"damaged")
    metadata, labels = archive.latest_labels([old, future], "2026-27", old_time)
    assert metadata["capture_id"] == old.name and labels.iloc[0]["points"] == 2


def test_overlapping_source_batches_require_explicit_selection(monkeypatch):
    first, second = Path("a"), Path("b")
    manifests = {
        first: {
            "season": "2026-27",
            "capture_id": "a",
            "snapshot_id": "s1",
            "history_run_id": "h1",
            "snapshot_completed_at": "2026-01-01T10:00:00Z",
            "source_window_started_at": "2026-01-01T09:59:00Z",
            "history_completed_at": "2026-01-01T10:20:00Z",
        },
        second: {
            "season": "2026-27",
            "capture_id": "b",
            "snapshot_id": "s2",
            "history_run_id": "h2",
            "snapshot_completed_at": "2026-01-01T10:10:00Z",
            "source_window_started_at": "2026-01-01T10:09:00Z",
            "history_completed_at": "2026-01-01T10:30:00Z",
        },
    }
    receipt = {"recorded_at": "2026-01-01T10:40:00Z"}
    monkeypatch.setattr(archive, "read_json", lambda path: receipt)
    monkeypatch.setattr(archive, "verify_capture", lambda path: (manifests[path], receipt))
    with pytest.raises(ValueError, match="Overlapping or unknown source windows"):
        archive.latest_labels([first, second], "2026-27", "2026-01-01T11:00:00Z")
    manifests[second]["source_window_started_at"] = None
    manifests[second]["snapshot_completed_at"] = "2026-01-01T10:25:00Z"
    with pytest.raises(ValueError, match="Overlapping or unknown source windows"):
        archive.latest_labels([first, second], "2026-27", "2026-01-01T11:00:00Z")


def test_missing_receipt_cannot_be_used(tmp_path):
    path = tmp_path / "incomplete"
    path.mkdir()
    with pytest.raises(OSError):
        archive.verify_capture(path)


def test_checked_deadline_evidence_and_required_feature_missing(monkeypatch):
    capture, evidence = Path("original"), Path("checked")
    initial = {
        "capture_id": "original",
        "season": "2026-27",
        "event_id": 1,
        "deadline_observed": "2026-08-01T11:00:00Z",
        "snapshot_completed_at": "2026-08-01T09:30:00Z",
        "history_completed_at": "2026-08-01T09:50:00Z",
    }
    final = {"capture_id": "checked", "season": "2026-27", "event_id": 1}

    def verified(path):
        return (
            (initial, {"recorded_at": "2026-08-01T10:00:00Z"})
            if path == capture
            else (final, {"recorded_at": "2026-08-01T12:01:00Z"})
        )

    monkeypatch.setattr(archive, "verify_capture", verified)
    monkeypatch.setattr(
        archive,
        "read_json",
        lambda path: {"sources": {"bootstrap": {"fetched_at": "2026-08-01T12:00:00Z"}}},
    )

    fixture_event = [1]
    no_history = [False]

    def parquet(path):
        if path.name == "events.parquet":
            return pd.DataFrame(
                [
                    {
                        "id": 1,
                        "data_checked": True,
                        "finished": True,
                        "deadline_time": "2026-08-01T11:00:00Z",
                    }
                ]
            )
        if path.name == "fixtures.parquet":
            return pd.DataFrame([{"id": 1, "event": fixture_event[0]}])
        if path.name == "player_fixture.parquet":
            rows = (
                []
                if no_history[0]
                else [{"element": 1, "fixture": 1, "round": 1, "expected_goals": None}]
            )
            return pd.DataFrame(rows, columns=["element", "fixture", "round", "expected_goals"])
        return pd.DataFrame(
            [
                {
                    "id": 1,
                    "team": 1,
                    "element_type": 1,
                    "now_cost": 45,
                    "status": "a",
                    "chance_of_playing_next_round": None,
                }
            ]
        )

    monkeypatch.setattr(archive.pd, "read_parquet", parquet)
    result = archive.check_capture(capture, "2026-08-01T10:30:00Z", evidence)
    assert result["eligible"]
    result = archive.check_capture(
        capture, "2026-08-01T10:30:00Z", evidence, ("chance_of_playing_next_round",)
    )
    assert not result["eligible"] and result["reason"] == "required_player_values_missing"
    result = archive.check_capture(
        capture,
        "2026-08-01T10:30:00Z",
        evidence,
        ("team",),
        ("expected_goals",),
    )
    assert not result["eligible"] and result["reason"] == "required_history_values_missing"
    no_history[0] = True
    result = archive.check_capture(
        capture, "2026-08-01T10:30:00Z", evidence, ("team",), ("expected_goals",)
    )
    assert not result["eligible"] and result["reason"] == "required_player_histories_missing"
    no_history[0] = False
    fixture_event[0] = None
    result = archive.check_capture(capture, "2026-08-01T10:30:00Z", evidence)
    assert (
        not result["eligible"]
        and result["reason"] == "fixture_assignment_incomplete_or_conflicting"
    )
    monkeypatch.setattr(
        archive,
        "read_json",
        lambda path: {"sources": {"bootstrap": {"fetched_at": "2026-08-01T10:59:00Z"}}},
    )
    with pytest.raises(ValueError, match="fetched after the deadline"):
        archive.check_capture(capture, "2026-08-01T10:30:00Z", evidence)


def test_snapshot_only_deadline_evidence_cannot_backdate_a_capture(tmp_path, monkeypatch):
    gw2_capture = build_capture(tmp_path, monkeypatch)
    manifest, _ = archive.verify_capture(gw2_capture)
    base = tmp_path / "processed" / manifest["snapshot_id"]
    history = tmp_path / "processed" / "player-history" / manifest["history_run_id"]
    evidence = archive.seal_deadline_evidence(tmp_path, base, 1)
    evidence_meta, _ = archive.verify_deadline_evidence(evidence)
    assert evidence_meta["event_id"] == 1
    with pytest.raises(ValueError, match="another season or event"):
        archive.check_capture(gw2_capture, datetime.now(UTC).isoformat(), evidence)
    late_gw1_capture = archive.seal_capture(tmp_path, base, history, 1)
    forecast = (datetime.now(UTC) - timedelta(days=4)).isoformat()
    result = archive.check_capture(late_gw1_capture, forecast, evidence)
    assert not result["eligible"] and result["reason"] == "capture_after_effective_cutoff"
    with pytest.raises(ValueError, match="not checked"):
        archive.seal_deadline_evidence(tmp_path, base, 2)


def test_tampered_snapshot_only_deadline_evidence_is_rejected(tmp_path, monkeypatch):
    capture = build_capture(tmp_path, monkeypatch)
    manifest, _ = archive.verify_capture(capture)
    base = tmp_path / "processed" / manifest["snapshot_id"]
    evidence = archive.seal_deadline_evidence(tmp_path, base, 1)
    with (evidence / "snapshot" / "events.parquet").open("ab") as handle:
        handle.write(b"tamper")
    with pytest.raises(ValueError, match="content changed"):
        archive.verify_deadline_evidence(evidence)


def test_double_gameweek_keeps_fixtures_separate_and_unassigned_unknown(tmp_path):
    base, hist = tmp_path / "base", tmp_path / "hist"
    base.mkdir()
    hist.mkdir()
    source_time = "2026-09-10T12:00:00Z"
    (base / "manifest.json").write_text(
        json.dumps(
            {
                "sources": {
                    "fixtures": {"fetched_at": source_time},
                    "bootstrap": {"fetched_at": source_time},
                }
            }
        )
    )
    pd.DataFrame(
        [
            {
                "id": 1,
                "event": 1,
                "finished": True,
                "team_h_score": 0,
                "team_a_score": 0,
                "kickoff_time": "2026-09-01T12:00:00Z",
            },
            {
                "id": 2,
                "event": 1,
                "finished": True,
                "team_h_score": 1,
                "team_a_score": 0,
                "kickoff_time": "2026-09-02T12:00:00Z",
            },
            {
                "id": 3,
                "event": None,
                "finished": True,
                "team_h_score": 0,
                "team_a_score": 0,
                "kickoff_time": "2026-09-03T12:00:00Z",
            },
        ]
    ).to_parquet(base / "fixtures.parquet")
    pd.DataFrame(
        [{"id": 1, "data_checked": True, "finished": True, "deadline_time": "2026-08-31T12:00:00Z"}]
    ).to_parquet(base / "events.parquet")
    pd.DataFrame(
        [
            {
                "season": "2026-27",
                "element": 1,
                "fixture": fixture,
                "round": 1,
                "total_points": 2,
                "kickoff_time": f"2026-09-0{fixture}T12:00:00Z",
                "fetched_at": source_time,
            }
            for fixture in (1, 2, 3)
        ]
    ).to_parquet(hist / "player_fixture.parquet")
    labels = archive._make_labels(base, hist)
    assert labels["fixture_id"].tolist() == [1, 2, 3]
    assert labels["eligible"].tolist() == [True, True, False]
    assert labels.iloc[2]["reason"] == "event_missing_or_unknown"


def test_strict_inputs_drop_provisional_history_and_raw_scores(tmp_path, monkeypatch):
    base = tmp_path / "snapshot"
    hist = tmp_path / "history"
    base.mkdir()
    hist.mkdir()
    for name in ("teams", "events", "positions"):
        pd.DataFrame({"id": [1]}).to_parquet(base / f"{name}.parquet")
    pd.DataFrame({"id": [1]}).to_parquet(base / "players.parquet")
    pd.DataFrame({"id": [1, 2], "team_h_score": [0, 3], "team_a_score": [0, 2]}).to_parquet(
        base / "fixtures.parquet"
    )
    pd.DataFrame(
        {
            "season": ["2026-27", "2026-27"],
            "element": [1, 1],
            "fixture": [1, 2],
            "total_points": [2, 9],
        }
    ).to_parquet(hist / "player_fixture.parquet")
    pd.DataFrame(
        {
            "season": ["2026-27", "2026-27"],
            "player_id": [1, 1],
            "fixture_id": [1, 2],
            "eligible": [True, False],
        }
    ).to_parquet(tmp_path / "labels.parquet")
    monkeypatch.setattr(archive, "check_capture", lambda *args: {"eligible": True})
    status, tables = archive.strict_inputs(tmp_path, "2026-08-01T10:00:00Z", Path("evidence"))
    assert status["players_without_eligible_history_rows"] == 0
    assert tables["player_fixture_history"]["fixture"].tolist() == [1]
    assert "team_h_score" not in tables["fixtures"] and "team_a_score" not in tables["fixtures"]
    pending = {
        "eligible": False,
        "reason": "awaiting_checked_deadline_evidence",
        "deadline_observed": (datetime.now(UTC) + timedelta(hours=1)).isoformat(),
        "required_player_field_missing_counts": {"status": 0},
        "required_history_field_missing_counts": {},
        "players_without_history_rows": 0,
        "unassigned_fixture_count": 0,
        "uncertain_history_assignment_count": 0,
    }
    monkeypatch.setattr(archive, "check_capture", lambda *args: dict(pending))
    status, tables = archive.provisional_inputs(tmp_path, datetime.now(UTC).isoformat())
    assert not status["eligible"]
    assert status["input_mode"] == "provisional_live_deadline_unconfirmed"
    assert tables["player_fixture_history"]["fixture"].tolist() == [1]
    pending["unassigned_fixture_count"] = 1
    with pytest.raises(ValueError, match="incomplete"):
        archive.provisional_inputs(tmp_path, datetime.now(UTC).isoformat())
    pending["unassigned_fixture_count"] = 0
    with pytest.raises(ValueError, match="present or past"):
        archive.provisional_inputs(tmp_path, (datetime.now(UTC) + timedelta(minutes=1)).isoformat())
    monkeypatch.setattr(archive, "check_capture", lambda *args: {"eligible": True})
    pd.DataFrame({"id": [1, 2]}).to_parquet(base / "players.parquet")
    with pytest.raises(ValueError, match="required_finalized_histories_missing"):
        archive.strict_inputs(
            tmp_path,
            "2026-08-01T10:00:00Z",
            Path("evidence"),
            required_history_fields=("total_points",),
        )
    monkeypatch.setattr(
        archive, "check_capture", lambda *args: {"eligible": False, "reason": "late"}
    )
    with pytest.raises(ValueError, match="ineligible: late"):
        archive.strict_inputs(tmp_path, "2026-08-01T10:00:00Z", Path("evidence"))
