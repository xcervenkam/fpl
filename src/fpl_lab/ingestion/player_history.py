"""Resumable, rate-limited import of public per-player histories."""

import argparse
import hashlib
import json
import math
import os
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pandas as pd

from fpl_lab.ingestion.fpl_api import BASE_URL, fetch_path

HISTORY_FIELDS = [
    "element", "fixture", "round", "opponent_team", "was_home", "kickoff_time", "minutes",
    "total_points", "goals_scored", "assists", "clean_sheets", "goals_conceded", "saves",
    "bonus", "bps", "expected_goals", "expected_assists", "expected_goals_conceded",
]
NUMERIC_STRINGS = ["expected_goals", "expected_assists", "expected_goals_conceded"]


class RateLimiter:
    """Space request starts, including retries, by at least the configured interval."""

    def __init__(self, interval: float):
        if not math.isfinite(interval) or interval < 1:
            raise ValueError("interval must be at least one second")
        self.interval = interval
        self.next_start = 0.0

    def wait(self):
        delay = self.next_start - time.monotonic()
        if delay > 0:
            time.sleep(delay)
        self.next_start = time.monotonic() + self.interval


def atomic_write(path: Path, data: bytes) -> None:
    """Replace one checkpoint file only after its complete content is written."""
    temp = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
    with temp.open("xb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    temp.replace(path)


def validate_payload(payload: object, player_id: int) -> list[dict]:
    if not isinstance(payload, dict) or not all(
        isinstance(payload.get(key), list) for key in ("history", "history_past", "fixtures")
    ):
        raise ValueError(f"player {player_id}: invalid summary root")
    seen = set()
    for row in payload["history"]:
        if not isinstance(row, dict) or any(
            field not in row for field in HISTORY_FIELDS if field not in NUMERIC_STRINGS
        ):
            raise ValueError(f"player {player_id}: missing history fields")
        if type(row["element"]) is not int or row["element"] != player_id:
            raise ValueError(f"player {player_id}: mismatched player ID")
        fixture = row["fixture"]
        if type(fixture) is not int or fixture <= 0 or fixture in seen:
            raise ValueError(f"player {player_id}: invalid or duplicate fixture ID")
        seen.add(fixture)
        for field in ("round", "opponent_team", "minutes"):
            if type(row[field]) is not int or row[field] < 0:
                raise ValueError(f"player {player_id}: invalid {field}")
        if type(row["was_home"]) is not bool:
            raise ValueError(f"player {player_id}: invalid home flag")
        for field in (
            "total_points", "goals_scored", "assists", "clean_sheets", "goals_conceded",
            "saves", "bonus", "bps",
        ):
            if type(row[field]) is not int:
                raise ValueError(f"player {player_id}: invalid {field}")
        try:
            kickoff = datetime.fromisoformat(row["kickoff_time"])
            if kickoff.utcoffset() is None:
                raise ValueError("missing timezone")
        except (ValueError, TypeError) as exc:
            raise ValueError(f"player {player_id}: invalid kickoff") from exc
        for field in NUMERIC_STRINGS:
            if row.get(field) is None:
                continue
            try:
                value = float(row[field])
                if not math.isfinite(value) or value < 0:
                    raise ValueError("invalid number")
            except (TypeError, ValueError) as exc:
                raise ValueError(f"player {player_id}: invalid {field}") from exc
    return payload["history"]


def read_valid_player(run_dir: Path, player_id: int):
    """Trust a checkpoint only if content, metadata hash and schema agree."""
    try:
        raw = (run_dir / f"{player_id}.json").read_bytes()
        meta = json.loads((run_dir / f"{player_id}.meta.json").read_text(encoding="utf-8"))
        if meta["player_id"] != player_id or meta["sha256"] != hashlib.sha256(raw).hexdigest():
            return None
        if datetime.fromisoformat(meta["fetched_at"]).utcoffset() is None:
            return None
        payload = json.loads(raw)
        validate_payload(payload, player_id)
        return payload, meta
    except (OSError, KeyError, TypeError, ValueError):
        return None


def create_run(data_dir: Path, snapshot_dir: Path) -> Path:
    """Freeze player universe and fixture reference at the start of an import."""
    baseline = json.loads((snapshot_dir / "manifest.json").read_text(encoding="utf-8"))
    players = pd.read_parquet(snapshot_dir / "players.parquet")
    if players.empty or players["id"].duplicated().any():
        raise ValueError("baseline player roster is empty or contains duplicates")
    ids = sorted(int(value) for value in players["id"])
    run_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid4().hex[:8]
    run_dir = data_dir / "raw" / "player-history" / run_id
    run_dir.mkdir(parents=True, exist_ok=False)
    # Copy the reference tables, so resumption does not depend on a mutable path.
    for name in ("players.parquet", "fixtures.parquet"):
        atomic_write(run_dir / name, (snapshot_dir / name).read_bytes())
    info = {
        "run_id": run_id, "season": baseline["season"], "baseline_snapshot": baseline,
        "started_at": datetime.now(UTC).isoformat(), "player_ids": ids,
    }
    atomic_write(run_dir / "run.json", json.dumps(info, indent=2).encode())
    return run_dir


def normalize_histories(run_dir: Path, info: dict) -> pd.DataFrame:
    """Use match-level keys and derive team at fixture from the frozen schedule."""
    fixtures = pd.read_parquet(run_dir / "fixtures.parquet").set_index("id")
    rows = []
    for player_id in info["player_ids"]:
        item = read_valid_player(run_dir, player_id)
        if item is None:
            raise ValueError(f"Missing or corrupt checkpoint for player {player_id}")
        payload, meta = item
        for original in payload["history"]:
            row = {field: original.get(field) for field in HISTORY_FIELDS}
            fixture_id = row["fixture"]
            if fixture_id not in fixtures.index:
                raise ValueError(f"player {player_id}: fixture {fixture_id} missing in baseline")
            match = fixtures.loc[fixture_id]
            own_team = int(match["team_h"] if row["was_home"] else match["team_a"])
            opponent = int(match["team_a"] if row["was_home"] else match["team_h"])
            if opponent != row["opponent_team"]:
                raise ValueError(f"player {player_id}: opponent conflicts with fixture")
            row.update(
                season=info["season"], team_at_fixture=own_team, fetched_at=meta["fetched_at"]
            )
            rows.append(row)
    frame = pd.DataFrame(rows, columns=["season", *HISTORY_FIELDS, "team_at_fixture", "fetched_at"])
    if not frame.empty:
        for field in NUMERIC_STRINGS:
            frame[field] = pd.to_numeric(frame[field], errors="raise")
        frame["kickoff_time"] = pd.to_datetime(frame["kickoff_time"], utc=True)
        frame["fetched_at"] = pd.to_datetime(frame["fetched_at"], utc=True)
    return frame


def import_run(data_dir: Path, run_dir: Path, interval: float = 1.0, progress=print) -> Path:
    """Resume missing/invalid checkpoints; publish only once the frozen roster is complete."""
    info = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    if len(set(info["player_ids"])) != len(info["player_ids"]):
        raise ValueError("run has duplicate player IDs")
    limiter = RateLimiter(interval)
    output = data_dir / "processed" / "player-history" / info["run_id"]
    if output.exists():
        raise ValueError("run is already complete; start a new run to refresh")
    for index, player_id in enumerate(info["player_ids"], 1):
        if read_valid_player(run_dir, player_id) is None:
            path = f"element-summary/{player_id}/"
            started_at = datetime.now(UTC).isoformat()
            raw, fetched_at = fetch_path(path, before_attempt=limiter.wait, stop_on_rate_limit=True)
            payload = json.loads(raw)
            validate_payload(payload, player_id)
            meta = {
                "player_id": player_id, "fetch_started_at": started_at, "fetched_at": fetched_at,
                "url": BASE_URL + path, "sha256": hashlib.sha256(raw).hexdigest(),
            }
            atomic_write(run_dir / f"{player_id}.json", raw)
            atomic_write(run_dir / f"{player_id}.meta.json", json.dumps(meta).encode())
        if index % 25 == 0 or index == len(info["player_ids"]):
            progress(f"Processed {index}/{len(info['player_ids'])} player histories", flush=True)
    frame = normalize_histories(run_dir, info)
    staging = output.with_name(f".partial-{info['run_id']}-{uuid4().hex[:8]}")
    staging.mkdir(parents=True, exist_ok=False)
    frame.to_parquet(staging / "player_fixture.parquet", index=False)
    manifest = {
        "run_id": info["run_id"], "season": info["season"],
        "started_at": info["started_at"], "completed_at": datetime.now(UTC).isoformat(),
        "baseline_snapshot_id": info["baseline_snapshot"]["snapshot_id"],
        "players_expected": len(info["player_ids"]), "players_complete": len(info["player_ids"]),
        "player_fixture_rows": len(frame),
    }
    atomic_write(staging / "manifest.json", json.dumps(manifest, indent=2).encode())
    staging.rename(output)
    return output


def main():
    parser = argparse.ArgumentParser(description="Import or resume player histories")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--snapshot", type=Path, help="Completed baseline snapshot directory")
    group.add_argument("--resume", type=Path, help="Existing raw player-history run directory")
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument(
        "--interval", type=float, default=1.0, help="Seconds between request starts"
    )
    args = parser.parse_args()
    try:
        RateLimiter(args.interval)  # Reject bad settings before creating a run.
        run_dir = create_run(args.data_dir, args.snapshot) if args.snapshot else args.resume
        print(f"Resume checkpoint: {run_dir}", flush=True)
        output = import_run(args.data_dir, run_dir, args.interval)
        print(f"Completed: {output}")
    except (Exception, KeyboardInterrupt) as exc:
        parser.exit(1, f"Import stopped; retain the checkpoint and use --resume: {exc}\n")


if __name__ == "__main__":
    main()
