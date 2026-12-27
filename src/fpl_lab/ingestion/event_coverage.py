"""Compare gameweek live aggregates with imported player-fixture histories."""

import argparse
import hashlib
import json
import math
from pathlib import Path

import pandas as pd

from fpl_lab.ingestion.fpl_api import BASE_URL, fetch_path
from fpl_lab.ingestion.player_history import RateLimiter, atomic_write

FIELDS = (
    "minutes", "goals_scored", "assists", "total_points", "bonus",
    "expected_goals", "expected_assists", "expected_goals_conceded",
)


def compare_event(frame: pd.DataFrame, event: int, payload: dict) -> dict:
    """Compare observed history rows only; missing is never counted as zero."""
    elements = payload.get("elements") if isinstance(payload, dict) else None
    if not isinstance(elements, list) or any(not isinstance(item, dict) for item in elements):
        raise ValueError(f"GW{event}: unexpected live response")
    by_id = {}
    for item in elements:
        player = item.get("id")
        if type(player) is not int or player in by_id:
            raise ValueError(f"GW{event}: invalid or duplicate live player ID")
        by_id[player] = item
    rows = frame[frame["round"] == event]
    groups = list(rows.groupby("element"))
    fields = {
        field: {"compared": 0, "matched": 0, "different": 0, "missing": 0} for field in FIELDS
    }
    fixture_sets = {"compared": 0, "matched": 0, "different": 0, "missing": 0}
    missing_players = 0
    for player_id, player_rows in groups:
        item = by_id.get(int(player_id))
        if item is None:
            missing_players += 1
            continue
        stats = item.get("stats")
        for field in FIELDS:
            out = fields[field]
            if (
                not isinstance(stats, dict)
                or stats.get(field) is None
                or player_rows[field].isna().any()
            ):
                out["missing"] += 1
                continue
            try:
                actual = float(stats[field])
                expected = float(player_rows[field].sum())
                if not math.isfinite(actual) or not math.isfinite(expected):
                    raise ValueError("non-finite")
            except (TypeError, ValueError):
                out["missing"] += 1
                continue
            out["compared"] += 1
            out["matched" if math.isclose(actual, expected, abs_tol=1e-6) else "different"] += 1
        explain = item.get("explain")
        if not isinstance(explain, list) or any(
            not isinstance(entry, dict) or type(entry.get("fixture")) is not int
            for entry in explain
        ):
            fixture_sets["missing"] += 1
        else:
            live_fixtures = {entry["fixture"] for entry in explain}
            history_fixtures = set(int(value) for value in player_rows["fixture"])
            fixture_sets["compared"] += 1
            fixture_sets["matched" if live_fixtures == history_fixtures else "different"] += 1
    return {
        "event": event, "history_rows": len(rows), "history_players": len(groups),
        "live_players": len(by_id), "history_players_absent_from_live": missing_players,
        "field_comparison": fields, "fixture_set_comparison": fixture_sets,
        "live_stats_fields": sorted({key for item in elements for key in item.get("stats", {})}),
        "explain_stat_identifiers": sorted({
            stat.get("identifier") for item in elements for entry in item.get("explain", [])
            for stat in entry.get("stats", []) if isinstance(stat.get("identifier"), str)
        }),
    }


def main():
    parser = argparse.ArgumentParser(description="Compare historical events with player histories")
    parser.add_argument("--history", type=Path, required=True, help="Completed history directory")
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    args = parser.parse_args()
    try:
        manifest = json.loads((args.history / "manifest.json").read_text(encoding="utf-8"))
        frame = pd.read_parquet(args.history / "player_fixture.parquet")
        if frame.empty:
            raise ValueError("No history rows are available for comparison")
        raw_dir = args.data_dir / "raw" / "event-coverage" / manifest["run_id"]
        raw_dir.mkdir(parents=True, exist_ok=True)
        limiter = RateLimiter(1.0)
        results = []
        for event in sorted(int(value) for value in frame["round"].unique()):
            path = f"event/{event}/live/"
            body, fetched_at = fetch_path(
                path, before_attempt=limiter.wait, stop_on_rate_limit=True
            )
            atomic_write(raw_dir / f"gw{event}.json", body)
            result = compare_event(frame, event, json.loads(body))
            result["fetched_at"] = fetched_at
            result["source_url"] = BASE_URL + path
            result["sha256"] = hashlib.sha256(body).hexdigest()
            results.append(result)
            print(f"Compared GW{event}: {result['history_players']} history players", flush=True)
        report = {"history_run_id": manifest["run_id"], "events": results}
        atomic_write(raw_dir / "comparison.json", json.dumps(report, indent=2).encode())
        print(f"Comparison report: {raw_dir / 'comparison.json'}")
    except Exception as exc:
        parser.exit(1, f"Comparison stopped: {exc}\n")


if __name__ == "__main__":
    main()
