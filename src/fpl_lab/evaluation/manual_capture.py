"""Manual capture and conservative, auditable point-in-time checks."""

import argparse
import json
from pathlib import Path

from fpl_lab.evaluation.archive import (
    check_capture,
    latest_labels,
    seal_capture,
    seal_deadline_evidence,
    verify_capture,
    verify_deadline_evidence,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Seal and check manual FPL data captures")
    commands = parser.add_subparsers(dest="command", required=True)
    seal = commands.add_parser("seal", help="Copy, validate and record a completed batch")
    seal.add_argument("--snapshot", type=Path, required=True)
    seal.add_argument("--history", type=Path, required=True)
    seal.add_argument("--event", type=int, required=True)
    seal.add_argument("--data-dir", type=Path, default=Path("data"))
    evidence = commands.add_parser(
        "seal-deadline", help="Record checked deadline evidence from a completed snapshot"
    )
    evidence.add_argument("--snapshot", type=Path, required=True)
    evidence.add_argument("--event", type=int, required=True)
    evidence.add_argument("--data-dir", type=Path, default=Path("data"))
    check = commands.add_parser("check", help="Assess a batch for a specified forecast time")
    check.add_argument("--capture", type=Path, required=True)
    check.add_argument("--forecast-at", required=True, help="Timezone-aware ISO-8601 timestamp")
    check.add_argument("--deadline-evidence", type=Path)
    check.add_argument(
        "--require-player-field",
        action="append",
        default=[],
        help="Also require this player field for every player; repeat as needed",
    )
    check.add_argument(
        "--require-history-field",
        action="append",
        default=[],
        help="Also require this field for every observed history row; repeat as needed",
    )
    labels = commands.add_parser(
        "labels", help="Inspect the newest label version available as of time"
    )
    labels.add_argument("--captures", type=Path, nargs="+", required=True)
    labels.add_argument("--season", required=True)
    labels.add_argument("--as-of", required=True, help="Timezone-aware ISO-8601 timestamp")
    args = parser.parse_args()
    try:
        if args.command == "seal":
            path = seal_capture(args.data_dir, args.snapshot, args.history, args.event)
            manifest, receipt = verify_capture(path)
            print(
                json.dumps(
                    {
                        "capture": str(path),
                        "recorded_at": receipt["recorded_at"],
                        "deadline_observed": manifest["deadline_observed"],
                        "players": manifest["players_expected"],
                        "unknown_fetch_start_count": manifest["unknown_fetch_start_count"],
                        "note": "Deadline evidence is required for strict retrospective use.",
                    },
                    indent=2,
                )
            )
        elif args.command == "seal-deadline":
            path = seal_deadline_evidence(args.data_dir, args.snapshot, args.event)
            manifest, receipt = verify_deadline_evidence(path)
            print(
                json.dumps(
                    {
                        "evidence": str(path),
                        "recorded_at": receipt["recorded_at"],
                        "deadline": manifest["confirmed_deadline"],
                    },
                    indent=2,
                )
            )
        elif args.command == "check":
            fields = ("team", "element_type", "now_cost", "status", *args.require_player_field)
            result = check_capture(
                args.capture,
                args.forecast_at,
                args.deadline_evidence,
                fields,
                tuple(args.require_history_field),
            )
            print(json.dumps(result, indent=2))
            if not result["eligible"]:
                raise SystemExit(2)
        else:
            provenance, frame = latest_labels(args.captures, args.season, args.as_of)
            print(json.dumps({**provenance, "eligible_rows": len(frame)}, indent=2))
    except (OSError, KeyError, TypeError, ValueError) as exc:
        parser.exit(1, f"Capture check failed: {exc}\n")


if __name__ == "__main__":
    main()
