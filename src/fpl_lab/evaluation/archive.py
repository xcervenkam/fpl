"""Seal complete local data and select versioned FPL labels without future leakage."""

import hashlib
import json
import shutil
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pandas as pd

from fpl_lab.evaluation.policy import assess_cutoff, fpl_points_gate, is_true, utc_time
from fpl_lab.ingestion.fpl_api import BASE_URL, ENDPOINTS
from fpl_lab.ingestion.normalize import normalize_snapshot
from fpl_lab.ingestion.player_history import atomic_write, normalize_histories, read_valid_player

SNAPSHOT_TABLES = ("players", "teams", "events", "positions", "fixtures")
CAPTURE_SCHEMA_VERSION = 4
TRANSFORMATION_VERSION = "manual-capture-v1"
LABEL_POLICY_VERSION = "fpl-points-conservative-v1"


def read_json(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object: {path.name}")
    return value


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _copy_file(src: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)


def _same_table(expected: pd.DataFrame, observed: pd.DataFrame, name: str) -> None:
    try:
        pd.testing.assert_frame_equal(
            expected.reset_index(drop=True),
            observed.reset_index(drop=True),
            check_dtype=True,
            check_exact=True,
        )
    except AssertionError as exc:
        raise ValueError(f"{name} does not match validated raw source") from exc


def _id(value: object, label: str) -> str:
    if (
        not isinstance(value, str)
        or not value
        or value in {".", ".."}
        or any(
            c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_"
            for c in value
        )
    ):
        raise ValueError(f"Invalid {label}")
    return value


def _validate_snapshot(base: Path, raw_base: Path) -> tuple[dict, dict[str, pd.DataFrame]]:
    """Verify raw source bytes, timestamps and all normalized snapshot tables."""
    snapshot = read_json(base / "manifest.json")
    _id(snapshot.get("snapshot_id"), "snapshot ID")
    completed = utc_time(snapshot["completed_at"])
    if completed > datetime.now(UTC):
        raise ValueError("Snapshot completion time is in the future")
    bodies = {}
    for name in ("bootstrap", "fixtures"):
        source = snapshot["sources"][name]
        raw_path = raw_base / f"{name}.json"
        if source.get("url") != BASE_URL + ENDPOINTS[name] or source.get("sha256") != file_hash(
            raw_path
        ):
            raise ValueError(f"Snapshot {name} source or hash mismatch")
        if utc_time(source["fetched_at"]) > completed:
            raise ValueError(f"Snapshot {name} was fetched after snapshot completion")
        if source.get("fetch_started_at") is not None and utc_time(
            source["fetch_started_at"]
        ) > utc_time(source["fetched_at"]):
            raise ValueError(f"Snapshot {name} fetch start is after completion")
        bodies[name] = json.loads(raw_path.read_bytes())
    tables = normalize_snapshot(bodies["bootstrap"], bodies["fixtures"], snapshot["season"])
    for name, table in tables.items():
        _same_table(table, pd.read_parquet(base / f"{name}.parquet"), name)
        if snapshot.get("row_counts", {}).get(name) != len(table):
            raise ValueError(f"Snapshot {name} row count mismatch")
    return snapshot, tables


def _validate_sources(base: Path, raw_base: Path, hist: Path, raw_hist: Path) -> tuple[dict, dict]:
    """Rebuild each table from the retained raw bytes; reject partial or mixed batches."""
    snapshot, tables = _validate_snapshot(base, raw_base)
    history = read_json(hist / "manifest.json")
    run = read_json(raw_hist / "run.json")
    snapshot_id = _id(snapshot.get("snapshot_id"), "snapshot ID")
    run_id = _id(run.get("run_id"), "history run ID")
    if (
        history.get("run_id") != run_id
        or history.get("baseline_snapshot_id") != snapshot_id
        or run.get("baseline_snapshot") != snapshot
        or history.get("season") != snapshot.get("season")
        or run.get("season") != snapshot.get("season")
    ):
        raise ValueError("History and snapshot provenance do not match")
    completed = utc_time(snapshot["completed_at"])
    if completed > utc_time(run["started_at"]) or run["started_at"] != history.get("started_at"):
        raise ValueError("History run does not follow the completed baseline")
    history_complete = utc_time(history["completed_at"])
    if history_complete < utc_time(run["started_at"]) or history_complete > datetime.now(UTC):
        raise ValueError("Invalid history completion time")
    for name in ("players", "fixtures"):
        if file_hash(base / f"{name}.parquet") != file_hash(raw_hist / f"{name}.parquet"):
            raise ValueError(f"History baseline {name} differs from snapshot")
    players = run.get("player_ids")
    if not isinstance(players, list) or any(type(pid) is not int or pid <= 0 for pid in players):
        raise ValueError("Invalid history player roster")
    if len(players) != len(set(players)) or set(players) != set(tables["players"]["id"]):
        raise ValueError("History player roster is incomplete or duplicated")
    if history.get("players_expected") != len(players) or history.get("players_complete") != len(
        players
    ):
        raise ValueError("History manifest is incomplete")
    for pid in players:
        item = read_valid_player(raw_hist, pid)
        if item is None:
            raise ValueError(f"History checkpoint for player {pid} is missing or corrupt")
        payload, meta = item
        if meta.get("url") != f"{BASE_URL}element-summary/{pid}/":
            raise ValueError(f"History source for player {pid} is invalid")
        if not completed <= utc_time(meta["fetched_at"]) <= history_complete:
            raise ValueError(f"History timestamp for player {pid} is outside the run")
        if any(
            utc_time(row["kickoff_time"]) > utc_time(meta["fetched_at"])
            for row in payload["history"]
        ):
            raise ValueError(f"History for player {pid} contains a future fixture")
        if meta.get("fetch_started_at") is not None and not (
            completed <= utc_time(meta["fetch_started_at"]) <= utc_time(meta["fetched_at"])
        ):
            raise ValueError(f"History fetch start for player {pid} is inconsistent")
    derived = normalize_histories(raw_hist, run)
    if history.get("player_fixture_rows") != len(derived):
        raise ValueError("History row count does not match manifest")
    _same_table(derived, pd.read_parquet(hist / "player_fixture.parquet"), "player histories")
    return snapshot, history


def _make_labels(base: Path, hist: Path) -> pd.DataFrame:
    fixtures = pd.read_parquet(base / "fixtures.parquet").set_index("id")
    events = pd.read_parquet(base / "events.parquet").set_index("id", drop=False)
    histories = pd.read_parquet(hist / "player_fixture.parquet")
    source = read_json(base / "manifest.json")["sources"]
    fixtures_observed = utc_time(source["fixtures"]["fetched_at"])
    events_observed = utc_time(source["bootstrap"]["fetched_at"])
    rows = []
    for player in histories.to_dict("records"):
        fixture_id = player["fixture"]
        if fixture_id not in fixtures.index:
            raise ValueError("History references an unknown fixture")
        fixture = fixtures.loc[fixture_id].to_dict()
        event_id = fixture["event"]
        event = (
            events.loc[event_id].to_dict()
            if not pd.isna(event_id) and event_id in events.index
            else None
        )
        eligible, reason = fpl_points_gate(fixture, event, player["round"])
        if eligible:
            try:
                kickoff = utc_time(fixture["kickoff_time"])
                history_kickoff = utc_time(player["kickoff_time"])
                if kickoff > fixtures_observed or kickoff != history_kickoff:
                    eligible, reason = False, "kickoff_inconsistent_or_after_observation"
                elif utc_time(event["deadline_time"]) > events_observed:
                    eligible, reason = False, "checked_before_deadline_observation"
            except TypeError, ValueError:
                eligible, reason = False, "kickoff_or_deadline_unknown"
        rows.append(
            {
                "season": player["season"],
                "player_id": player["element"],
                "fixture_id": fixture_id,
                "event_id": event_id,
                "history_round": player["round"],
                "points": player["total_points"],
                "fixture_finished": fixture["finished"],
                "home_score": fixture["team_h_score"],
                "away_score": fixture["team_a_score"],
                "event_checked": event.get("data_checked") if event else None,
                "eligible": eligible,
                "reason": reason,
                "history_fetched_at": player["fetched_at"],
            }
        )
    columns = [
        "season",
        "player_id",
        "fixture_id",
        "event_id",
        "history_round",
        "points",
        "fixture_finished",
        "home_score",
        "away_score",
        "event_checked",
        "eligible",
        "reason",
        "history_fetched_at",
    ]
    result = pd.DataFrame(rows, columns=columns)
    if result.duplicated(["season", "player_id", "fixture_id"]).any():
        raise ValueError("Duplicate player-fixture labels")
    return result


def seal_capture(data_dir: Path, snapshot_dir: Path, history_dir: Path, event_id: int) -> Path:
    """Copy and verify a completed batch; publish a receipt only after data are ready."""
    if type(event_id) is not int or event_id <= 0:
        raise ValueError("event must be a positive integer")
    source_snapshot = read_json(snapshot_dir / "manifest.json")
    source_history = read_json(history_dir / "manifest.json")
    snapshot_id = _id(source_snapshot.get("snapshot_id"), "snapshot ID")
    run_id = _id(source_history.get("run_id"), "history run ID")
    source_raw_base = data_dir / "raw" / snapshot_id
    source_raw_hist = data_dir / "raw" / "player-history" / run_id
    run = read_json(source_raw_hist / "run.json")
    players = run.get("player_ids")
    if not isinstance(players, list) or any(type(pid) is not int or pid <= 0 for pid in players):
        raise ValueError("Invalid player roster")
    capture_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid4().hex[:8]
    parent = data_dir / "processed" / "captures"
    staging = parent / f".partial-{capture_id}"
    staging.mkdir(parents=True, exist_ok=False)
    base, raw_base = staging / "snapshot", staging / "raw-snapshot"
    hist, raw_hist = staging / "history", staging / "raw-history"
    for name in ("manifest.json", *(f"{x}.parquet" for x in SNAPSHOT_TABLES)):
        _copy_file(snapshot_dir / name, base / name)
    for name in ("bootstrap.json", "fixtures.json"):
        _copy_file(source_raw_base / name, raw_base / name)
    for name in ("manifest.json", "player_fixture.parquet"):
        _copy_file(history_dir / name, hist / name)
    for name in ("run.json", "players.parquet", "fixtures.parquet"):
        _copy_file(source_raw_hist / name, raw_hist / name)
    for pid in players:
        for suffix in (".json", ".meta.json"):
            _copy_file(source_raw_hist / f"{pid}{suffix}", raw_hist / f"{pid}{suffix}")
    snapshot, history = _validate_sources(base, raw_base, hist, raw_hist)
    events = pd.read_parquet(base / "events.parquet")
    selected = events[events["id"] == event_id]
    if len(selected) != 1:
        raise ValueError("Target event not found in baseline")
    deadline = utc_time(selected.iloc[0]["deadline_time"])
    labels = _make_labels(base, hist)
    labels.to_parquet(staging / "labels.parquet", index=False)
    missing_fetch_starts = sum(
        1
        for name in ("bootstrap", "fixtures")
        if not snapshot["sources"][name].get("fetch_started_at")
    )
    missing_fetch_starts += sum(
        1 for pid in players if not read_json(raw_hist / f"{pid}.meta.json").get("fetch_started_at")
    )
    snapshot_starts = [
        snapshot["sources"][name].get("fetch_started_at") for name in ("bootstrap", "fixtures")
    ]
    source_window_start = (
        min(utc_time(value) for value in snapshot_starts).isoformat()
        if all(snapshot_starts)
        else None
    )
    files = {
        p.relative_to(staging).as_posix(): file_hash(p)
        for p in sorted(staging.rglob("*"))
        if p.is_file()
    }
    manifest = {
        "capture_id": capture_id,
        "schema_version": CAPTURE_SCHEMA_VERSION,
        "transformation_version": TRANSFORMATION_VERSION,
        "label_policy_version": LABEL_POLICY_VERSION,
        "season": snapshot["season"],
        "event_id": event_id,
        "deadline_observed": deadline.isoformat(),
        "snapshot_id": snapshot_id,
        "history_run_id": run_id,
        "snapshot_completed_at": snapshot["completed_at"],
        "source_window_started_at": source_window_start,
        "history_completed_at": history["completed_at"],
        "files": files,
        "players_expected": history["players_expected"],
        "label_rows": len(labels),
        "unknown_fetch_start_count": missing_fetch_starts,
    }
    atomic_write(staging / "capture.json", json.dumps(manifest, indent=2).encode())
    destination = parent / capture_id
    staging.rename(destination)
    # All data are already published before recording this conservative observation time.
    receipt = {
        "recorded_at": datetime.now(UTC).isoformat(),
        "capture_sha256": file_hash(destination / "capture.json"),
    }
    atomic_write(destination / "receipt.json", json.dumps(receipt, indent=2).encode())
    return destination


def verify_capture(path: Path) -> tuple[dict, dict]:
    """A missing receipt, changed file or inconsistent timeline invalidates the batch."""
    receipt = read_json(path / "receipt.json")
    if receipt.get("capture_sha256") != file_hash(path / "capture.json"):
        raise ValueError("Capture manifest hash mismatch")
    manifest = read_json(path / "capture.json")
    if (
        manifest.get("schema_version") != CAPTURE_SCHEMA_VERSION
        or manifest.get("transformation_version") != TRANSFORMATION_VERSION
        or manifest.get("label_policy_version") != LABEL_POLICY_VERSION
        or manifest.get("capture_id") != path.name
    ):
        raise ValueError("Invalid capture identity or schema")
    recorded = utc_time(receipt["recorded_at"])
    if recorded > datetime.now(UTC) or any(
        utc_time(manifest[key]) > recorded
        for key in ("snapshot_completed_at", "history_completed_at")
    ):
        raise ValueError("Capture timestamps are inconsistent")
    files = manifest.get("files")
    if not isinstance(files, dict) or not files:
        raise ValueError("Capture file inventory missing")
    actual = {p.relative_to(path).as_posix() for p in path.rglob("*") if p.is_file()}
    if actual != set(files) | {"capture.json", "receipt.json"}:
        raise ValueError("Capture file inventory has changed")
    for name, expected in files.items():
        if file_hash(path / name) != expected:
            raise ValueError(f"Capture content changed: {name}")
    return manifest, receipt


def seal_deadline_evidence(data_dir: Path, snapshot_dir: Path, event_id: int) -> Path:
    """Record checked post-deadline evidence without fetching all player histories again."""
    if type(event_id) is not int or event_id <= 0:
        raise ValueError("event must be a positive integer")
    original = read_json(snapshot_dir / "manifest.json")
    snapshot_id = _id(original.get("snapshot_id"), "snapshot ID")
    raw_source = data_dir / "raw" / snapshot_id
    evidence_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid4().hex[:8]
    parent = data_dir / "processed" / "deadline-evidence"
    staging = parent / f".partial-{evidence_id}"
    staging.mkdir(parents=True, exist_ok=False)
    base, raw = staging / "snapshot", staging / "raw-snapshot"
    for name in ("manifest.json", *(f"{x}.parquet" for x in SNAPSHOT_TABLES)):
        _copy_file(snapshot_dir / name, base / name)
    for name in ("bootstrap.json", "fixtures.json"):
        _copy_file(raw_source / name, raw / name)
    snapshot, tables = _validate_snapshot(base, raw)
    row = tables["events"][tables["events"]["id"] == event_id]
    if len(row) != 1 or not is_true(row.iloc[0]["data_checked"]):
        raise ValueError("Deadline evidence event is missing or not checked")
    if not is_true(row.iloc[0]["finished"]):
        raise ValueError("Deadline evidence event is not finished")
    deadline = utc_time(row.iloc[0]["deadline_time"])
    checked_at = utc_time(snapshot["sources"]["bootstrap"]["fetched_at"])
    if checked_at <= deadline:
        raise ValueError("Checked deadline evidence must be fetched after the deadline")
    files = {
        p.relative_to(staging).as_posix(): file_hash(p)
        for p in sorted(staging.rglob("*"))
        if p.is_file()
    }
    manifest = {
        "evidence_id": evidence_id,
        "schema_version": 2,
        "season": snapshot["season"],
        "event_id": event_id,
        "confirmed_deadline": deadline.isoformat(),
        "checked_at": checked_at.isoformat(),
        "snapshot_id": snapshot_id,
        "snapshot_completed_at": snapshot["completed_at"],
        "files": files,
    }
    atomic_write(staging / "evidence.json", json.dumps(manifest, indent=2).encode())
    destination = parent / evidence_id
    staging.rename(destination)
    receipt = {
        "recorded_at": datetime.now(UTC).isoformat(),
        "evidence_sha256": file_hash(destination / "evidence.json"),
    }
    atomic_write(destination / "receipt.json", json.dumps(receipt, indent=2).encode())
    return destination


def verify_deadline_evidence(path: Path) -> tuple[dict, dict]:
    receipt = read_json(path / "receipt.json")
    if receipt.get("evidence_sha256") != file_hash(path / "evidence.json"):
        raise ValueError("Deadline evidence manifest hash mismatch")
    manifest = read_json(path / "evidence.json")
    if manifest.get("schema_version") != 2 or manifest.get("evidence_id") != path.name:
        raise ValueError("Invalid deadline evidence identity or schema")
    recorded = utc_time(receipt["recorded_at"])
    if not (
        utc_time(manifest["confirmed_deadline"])
        < utc_time(manifest["checked_at"])
        <= utc_time(manifest["snapshot_completed_at"])
        <= recorded
        <= datetime.now(UTC)
    ):
        raise ValueError("Deadline evidence timestamps are inconsistent")
    files = manifest.get("files")
    if not isinstance(files, dict) or not files:
        raise ValueError("Deadline evidence file inventory missing")
    actual = {p.relative_to(path).as_posix() for p in path.rglob("*") if p.is_file()}
    if actual != set(files) | {"evidence.json", "receipt.json"}:
        raise ValueError("Deadline evidence file inventory has changed")
    for name, expected in files.items():
        if file_hash(path / name) != expected:
            raise ValueError(f"Deadline evidence content changed: {name}")
    return manifest, receipt


def check_capture(
    path: Path,
    forecast_at: object,
    deadline_evidence: Path | None = None,
    required_player_fields: tuple[str, ...] = ("team", "element_type", "now_cost", "status"),
    required_history_fields: tuple[str, ...] = (),
) -> dict:
    """Assess a frozen input batch; a later checked capture is only deadline evidence."""
    manifest, receipt = verify_capture(path)
    confirmed = None
    evidence_id = None
    if deadline_evidence is not None:
        if (deadline_evidence / "evidence.json").is_file():
            evidence, evidence_receipt = verify_deadline_evidence(deadline_evidence)
            evidence_id = evidence["evidence_id"]
        else:
            evidence, evidence_receipt = verify_capture(deadline_evidence)
            evidence_id = evidence["capture_id"]
        if (evidence["season"], evidence["event_id"]) != (manifest["season"], manifest["event_id"]):
            raise ValueError("Deadline evidence refers to another season or event")
        events = pd.read_parquet(deadline_evidence / "snapshot" / "events.parquet")
        row = events[events["id"] == manifest["event_id"]]
        if len(row) != 1 or not is_true(row.iloc[0]["data_checked"]):
            raise ValueError("Deadline evidence event is not checked")
        if not is_true(row.iloc[0]["finished"]):
            raise ValueError("Deadline evidence event is not finished")
        confirmed = utc_time(row.iloc[0]["deadline_time"])
        evidence_source = read_json(deadline_evidence / "snapshot" / "manifest.json")
        checked_at = utc_time(evidence_source["sources"]["bootstrap"]["fetched_at"])
        if checked_at <= confirmed or utc_time(evidence_receipt["recorded_at"]) < checked_at:
            raise ValueError("Checked deadline evidence must be fetched after the deadline")
    eligible, reason, cutoff = assess_cutoff(
        recorded_at=receipt["recorded_at"],
        source_deadline=manifest["deadline_observed"],
        forecast_at=forecast_at,
        confirmed_deadline=confirmed,
    )
    players = pd.read_parquet(path / "snapshot" / "players.parquet")
    fixtures = pd.read_parquet(path / "snapshot" / "fixtures.parquet")
    histories = pd.read_parquet(path / "history" / "player_fixture.parquet")
    coverage = {}
    for field in required_player_fields:
        if field not in players.columns:
            coverage[field] = len(players)
            continue
        values = players[field]
        missing = values.isna()
        if field == "status":
            missing = ~values.map(lambda x: isinstance(x, str) and bool(x.strip()))
        coverage[field] = int(missing.sum())
    history_coverage = {
        field: int(histories[field].isna().sum()) if field in histories else len(histories)
        for field in required_history_fields
    }
    history_players = set(histories["element"]) if not histories.empty else set()
    players_without_history = int((~players["id"].isin(history_players)).sum())
    unassigned_fixtures = int(fixtures["event"].isna().sum())
    uncertain_history_assignments = 0
    if not histories.empty:
        assignments = histories[["fixture", "round"]].merge(
            fixtures[["id", "event"]], left_on="fixture", right_on="id", how="left"
        )
        uncertain_history_assignments = int(
            (assignments["event"].isna() | assignments["event"].ne(assignments["round"])).sum()
        )
    if eligible and any(coverage.values()):
        eligible, reason = False, "required_player_values_missing"
    if eligible and any(history_coverage.values()):
        eligible, reason = False, "required_history_values_missing"
    if eligible and required_history_fields and players_without_history:
        eligible, reason = False, "required_player_histories_missing"
    if eligible and (unassigned_fixtures or uncertain_history_assignments):
        eligible, reason = False, "fixture_assignment_incomplete_or_conflicting"
    return {
        "capture_id": manifest["capture_id"],
        "season": manifest["season"],
        "event_id": manifest["event_id"],
        "recorded_at": receipt["recorded_at"],
        "snapshot_completed_at": manifest["snapshot_completed_at"],
        "history_completed_at": manifest["history_completed_at"],
        "deadline_observed": manifest["deadline_observed"],
        "confirmed_deadline": confirmed.isoformat() if confirmed else None,
        "deadline_evidence_id": evidence_id,
        "forecast_at": utc_time(forecast_at).isoformat(),
        "effective_cutoff": cutoff.isoformat(),
        "required_player_field_missing_counts": coverage,
        "required_history_field_missing_counts": history_coverage,
        "players_without_history_rows": players_without_history,
        "unassigned_fixture_count": unassigned_fixtures,
        "uncertain_history_assignment_count": uncertain_history_assignments,
        "scope": "Timing, assignments and selected fields only; not proof a forecast existed.",
        "eligible": eligible,
        "reason": reason,
    }


def latest_labels(captures: list[Path], season: str, as_of: object) -> tuple[dict, pd.DataFrame]:
    """Select one non-overlapping source batch, then eligible labels; never backfill."""
    cutoff = utc_time(as_of)
    batches = {}
    for path in captures:
        # A later capture must not affect an earlier view, even if it is corrupt.
        if utc_time(read_json(path / "receipt.json")["recorded_at"]) > cutoff:
            continue
        manifest, receipt = verify_capture(path)
        recorded = utc_time(receipt["recorded_at"])
        if manifest["season"] == season and recorded <= cutoff:
            key = (manifest["snapshot_id"], manifest["history_run_id"])
            current = batches.get(key)
            candidate = (recorded, manifest["capture_id"], path, manifest)
            if current is None or candidate[:2] > current[:2]:
                batches[key] = candidate
    candidates = sorted(batches.values(), key=lambda x: utc_time(x[3]["snapshot_completed_at"]))
    if not candidates:
        raise ValueError("No complete label version is available at the requested cutoff")
    for previous, following in zip(candidates, candidates[1:], strict=False):
        following_start = following[3].get("source_window_started_at")
        if following_start is None or utc_time(following_start) < utc_time(
            previous[3]["history_completed_at"]
        ):
            raise ValueError(
                "Overlapping or unknown source windows: select one explicit label version"
            )
    recorded, _, path, manifest = candidates[-1]
    labels = pd.read_parquet(path / "labels.parquet")
    eligible = labels.loc[labels["eligible"].eq(True).fillna(False)].copy()
    return {
        "capture_id": manifest["capture_id"],
        "observed_at": recorded.isoformat(),
        "as_of": cutoff.isoformat(),
        "season": season,
        "selection": "latest non-overlapping source batch; no cross-version backfill",
        "total_rows": len(labels),
        "ineligible_rows": len(labels) - len(eligible),
    }, eligible


def strict_inputs(
    capture: Path,
    forecast_at: object,
    deadline_evidence: Path,
    required_player_fields: tuple[str, ...] = ("team", "element_type", "now_cost", "status"),
    required_history_fields: tuple[str, ...] = (),
) -> tuple[dict, dict[str, pd.DataFrame]]:
    """Return guarded inputs, excluding provisional points and raw fixture scores.

    This is not a forecast or a model-specific feature pipeline. Callers must still
    validate their transformations and require every field they actually use.
    """
    status = check_capture(
        capture, forecast_at, deadline_evidence, required_player_fields, required_history_fields
    )
    if not status["eligible"]:
        raise ValueError(f"Strict input capture is ineligible: {status['reason']}")
    status["input_mode"] = "strict_retrospective"
    return _admissible_tables(capture, status, required_history_fields)


def provisional_inputs(
    capture: Path,
    forecast_at: object,
    required_player_fields: tuple[str, ...] = ("team", "element_type", "now_cost", "status"),
    required_history_fields: tuple[str, ...] = (),
) -> tuple[dict, dict[str, pd.DataFrame]]:
    """Prepare live inputs before the observed deadline, without claiming final confirmation."""
    status = check_capture(
        capture, forecast_at, None, required_player_fields, required_history_fields
    )
    if status["reason"] != "awaiting_checked_deadline_evidence":
        raise ValueError(f"Provisional input capture is ineligible: {status['reason']}")
    now = datetime.now(UTC)
    if utc_time(forecast_at) > now or now > utc_time(status["deadline_observed"]):
        raise ValueError(
            "Provisional inputs require a present or past forecast before the deadline"
        )
    if (
        any(status["required_player_field_missing_counts"].values())
        or any(status["required_history_field_missing_counts"].values())
        or (required_history_fields and status["players_without_history_rows"])
        or status["unassigned_fixture_count"]
        or status["uncertain_history_assignment_count"]
    ):
        raise ValueError("Provisional input capture is incomplete for the requested fields")
    status["input_mode"] = "provisional_live_deadline_unconfirmed"
    return _admissible_tables(capture, status, required_history_fields)


def _admissible_tables(
    capture: Path, status: dict, required_history_fields: tuple[str, ...]
) -> tuple[dict, dict[str, pd.DataFrame]]:
    tables = {
        name: pd.read_parquet(capture / "snapshot" / f"{name}.parquet") for name in SNAPSHOT_TABLES
    }
    # Scores are labels, not fixture-schedule inputs. Use a separately justified result policy.
    tables["fixtures"] = tables["fixtures"].drop(columns=["team_h_score", "team_a_score"])
    histories = pd.read_parquet(capture / "history" / "player_fixture.parquet")
    labels = pd.read_parquet(capture / "labels.parquet")
    accepted = labels.loc[
        labels["eligible"].eq(True).fillna(False),
        [
            "season",
            "player_id",
            "fixture_id",
        ],
    ].rename(columns={"player_id": "element", "fixture_id": "fixture"})
    if histories.empty:
        tables["player_fixture_history"] = histories
    else:
        tables["player_fixture_history"] = histories.merge(
            accepted, on=["season", "element", "fixture"], how="inner", validate="one_to_one"
        )
    finalized_players = set(tables["player_fixture_history"]["element"])
    without_finalized = int((~tables["players"]["id"].isin(finalized_players)).sum())
    status["players_without_eligible_history_rows"] = without_finalized
    if required_history_fields and without_finalized:
        raise ValueError("Input capture is incomplete: required_finalized_histories_missing")
    return status, tables
