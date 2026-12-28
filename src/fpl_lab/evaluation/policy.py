"""Conservative, explicit point-in-time and FPL-points eligibility rules."""

from datetime import UTC, datetime
from numbers import Integral

import pandas as pd


def utc_time(value: object) -> datetime:
    """Reject missing and timezone-naive times instead of inventing UTC."""
    if not isinstance(value, (str, datetime)):
        raise ValueError("a timezone-aware timestamp is required")
    try:
        parsed = datetime.fromisoformat(value) if isinstance(value, str) else value
        if parsed.utcoffset() is None:
            raise ValueError("timezone missing")
        return parsed.astimezone(UTC)
    except (ValueError, TypeError, OverflowError) as exc:
        raise ValueError("a valid timezone-aware timestamp is required") from exc


def is_true(value: object) -> bool:
    """Accept only actual Python/NumPy booleans, not truthy strings or integers."""
    return bool(value) if pd.api.types.is_bool(value) else False


def score_is_valid(value: object) -> bool:
    return isinstance(value, Integral) and not pd.api.types.is_bool(value) and value >= 0


def fpl_points_gate(fixture: dict, event: dict | None, history_round: object) -> tuple[bool, str]:
    """Eligibility policy, not an assertion that FPL can never revise its data."""
    if not is_true(fixture.get("finished")):
        return False, "fixture_not_finished_or_unknown"
    if not score_is_valid(fixture.get("team_h_score")) or not score_is_valid(
        fixture.get("team_a_score")
    ):
        return False, "score_missing_or_invalid"
    event_id = fixture.get("event")
    if pd.isna(event_id) or event is None or pd.isna(event.get("id")):
        return False, "event_missing_or_unknown"
    if event.get("id") != event_id:
        return False, "event_missing_or_unknown"
    if pd.isna(history_round) or history_round != event_id:
        return False, "history_event_mismatch"
    if not is_true(event.get("data_checked")):
        return False, "event_not_checked_or_unknown"
    if not is_true(event.get("finished")):
        return False, "event_not_finished_or_unknown"
    return True, "eligible"


def assess_cutoff(
    *,
    recorded_at: object,
    source_deadline: object,
    forecast_at: object,
    confirmed_deadline: object | None,
) -> tuple[bool, str, datetime]:
    """Require both a pre-forecast capture and independently checked deadline evidence."""
    recorded = utc_time(recorded_at)
    source = utc_time(source_deadline)
    forecast = utc_time(forecast_at)
    confirmed = utc_time(confirmed_deadline) if confirmed_deadline is not None else None
    cutoff = min(source, forecast, confirmed) if confirmed else min(source, forecast)
    if forecast > (min(source, confirmed) if confirmed else source):
        return False, "forecast_after_deadline", cutoff
    if recorded > cutoff:
        return False, "capture_after_effective_cutoff", cutoff
    if confirmed is None:
        return False, "awaiting_checked_deadline_evidence", cutoff
    return True, "eligible", cutoff
