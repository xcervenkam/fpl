"""Create versioned raw and validated local snapshots from public FPL data."""

import argparse
import hashlib
import json
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

from fpl_lab.ingestion.fpl_api import BASE_URL, ENDPOINTS, fetch_json
from fpl_lab.ingestion.normalize import normalize_snapshot

SCHEMA_VERSION = 2


def find_recent_snapshot(root: Path, season: str, max_age_minutes: int) -> Path | None:
    """Return a recent completed snapshot, ignoring partial/invalid manifests."""
    if max_age_minutes <= 0 or not root.exists():
        return None
    now = datetime.now(UTC)
    candidates = []
    for manifest_path in root.glob("*/manifest.json"):
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            created = datetime.fromisoformat(manifest["completed_at"])
            if (
                manifest["season"] == season
                and manifest["schema_version"] == SCHEMA_VERSION
                and created.tzinfo is not None
                and now - timedelta(minutes=max_age_minutes) <= created <= now
                and all((manifest_path.parent / f"{name}.parquet").is_file() for name in (
                    "players", "teams", "events", "positions", "fixtures"
                ))
            ):
                candidates.append((created, manifest_path.parent))
        except (ValueError, KeyError, TypeError, OSError):
            continue
    return max(candidates, default=(None, None), key=lambda item: item[0])[1]


def refresh_snapshot(data_dir: Path, season: str, max_age_minutes: int = 60) -> tuple[Path, bool]:
    """Return (completed snapshot path, reused cache); failed output is never published."""
    if not re.fullmatch(r"\d{4}-\d{2}", season) or (
        int(season[:4]) + 1
    ) % 100 != int(season[-2:]):
        raise ValueError("season must use consecutive years in YYYY-YY format")
    if max_age_minutes < 0:
        raise ValueError("max_age_minutes must be non-negative")
    processed = data_dir / "processed"
    cached = find_recent_snapshot(processed, season, max_age_minutes)
    if cached:
        return cached, True
    snapshot_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid4().hex[:8]
    raw_dir = data_dir / "raw" / snapshot_id
    raw_dir.mkdir(parents=True, exist_ok=False)
    bodies, metadata = {}, {}
    for name in ("bootstrap", "fixtures"):
        started_at = datetime.now(UTC).isoformat()
        body, fetched_at = fetch_json(name)
        (raw_dir / f"{name}.json").write_bytes(body)
        bodies[name] = json.loads(body)
        metadata[name] = {
            "url": BASE_URL + ENDPOINTS[name],
            "fetch_started_at": started_at,
            "fetched_at": fetched_at,
            "sha256": hashlib.sha256(body).hexdigest(),
        }
    tables = normalize_snapshot(bodies["bootstrap"], bodies["fixtures"], season)
    staging = processed / f".partial-{snapshot_id}"
    staging.mkdir(parents=True, exist_ok=False)
    for name, table in tables.items():
        table.to_parquet(staging / f"{name}.parquet", index=False)
    manifest = {
        "snapshot_id": snapshot_id,
        "schema_version": SCHEMA_VERSION,
        "season": season,
        "season_source": "user-supplied; not independently verified against API",
        "completed_at": datetime.now(UTC).isoformat(),
        "sources": metadata,
        "row_counts": {name: len(table) for name, table in tables.items()},
    }
    (staging / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    completed = processed / snapshot_id
    staging.rename(completed)
    return completed, False


def main() -> None:
    parser = argparse.ArgumentParser(description="Refresh validated public FPL snapshots")
    parser.add_argument("--season", required=True, help="Season identifier, e.g. 2026-27")
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--max-age-minutes", type=int, default=60, help="Use 0 to force refresh")
    args = parser.parse_args()
    try:
        path, cached = refresh_snapshot(args.data_dir, args.season, args.max_age_minutes)
    except Exception as exc:
        parser.exit(1, f"Snapshot refresh failed: {exc}\n")
    print(f"{'Reused' if cached else 'Created'} validated snapshot: {path}")


if __name__ == "__main__":
    main()
