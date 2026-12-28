"""Read and summarize local FPL snapshots independently of Streamlit."""

import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from fpl_lab.evaluation.archive import read_json, validate_snapshot
from fpl_lab.evaluation.policy import is_true, utc_time

SNAPSHOT_NAME = re.compile(r"\d{8}T\d{6}Z-[a-f0-9]{8}")


class SnapshotUnavailable(Exception):
    """No snapshot is present or the selected snapshot could not be verified."""


@dataclass
class SnapshotView:
    manifest: dict
    tables: dict[str, pd.DataFrame]


def load_latest_snapshot(data_dir: Path) -> SnapshotView:
    """Load the latest complete local snapshot; never silently replace a broken one."""
    processed = data_dir / "processed"
    if not processed.is_dir():
        raise SnapshotUnavailable("missing")
    candidates = [p for p in processed.iterdir() if p.is_dir() and SNAPSHOT_NAME.fullmatch(p.name)]
    if not candidates:
        raise SnapshotUnavailable("missing")
    try:
        observed = [
            (utc_time(read_json(p / "manifest.json")["completed_at"]), p) for p in candidates
        ]
        _, selected = max(observed, key=lambda x: (x[0], x[1].name))
        manifest, tables = validate_snapshot(selected, data_dir / "raw" / selected.name)
        if manifest["snapshot_id"] != selected.name:
            raise ValueError("Snapshot identity mismatch")
        return SnapshotView(manifest=manifest, tables=tables)
    except Exception as exc:
        raise SnapshotUnavailable("invalid") from exc


def source_age_hours(manifest: dict, now: datetime | None = None) -> float:
    """Age of the older response, not the age of the combined output."""
    current = utc_time(now or datetime.now(UTC))
    fetched = [
        utc_time(manifest["sources"][name]["fetched_at"]) for name in ("bootstrap", "fixtures")
    ]
    if any(value > current for value in fetched):
        raise SnapshotUnavailable("future")
    return (current - min(fetched)).total_seconds() / 3600


def fixture_state(fixture: dict, event: dict | None) -> str:
    """Use explicit flags; an unassigned or unchecked event cannot be called final."""
    if is_true(fixture.get("finished")):
        if event and is_true(event.get("finished")) and is_true(event.get("data_checked")):
            return "checked"
        return "awaiting_review"
    if is_true(fixture.get("finished_provisional")):
        return "provisional"
    return "not_finished"


def quality_summary(snapshot: SnapshotView) -> dict[str, int]:
    """Count unknown values without interpreting them as zero or as injuries."""
    players = snapshot.tables["players"]
    fixtures = snapshot.tables["fixtures"]
    events = snapshot.tables["events"]
    event_lookup = {int(row["id"]): row for row in events.to_dict("records")}
    review = 0
    for row in fixtures.to_dict("records"):
        event_id = row["event"]
        event = None if pd.isna(event_id) else event_lookup.get(int(event_id))
        if fixture_state(row, event) == "awaiting_review":
            review += 1
    return {
        "players": len(players),
        "teams": len(snapshot.tables["teams"]),
        "fixtures": len(fixtures),
        "missing_availability": int(players["chance_of_playing_next_round"].isna().sum()),
        "missing_xg": int(players["expected_goals"].isna().sum()),
        "missing_xa": int(players["expected_assists"].isna().sum()),
        "unassigned_fixtures": int(fixtures["event"].isna().sum()),
        "unknown_kickoffs": int(fixtures["kickoff_time"].isna().sum()),
        "awaiting_review": review,
    }
