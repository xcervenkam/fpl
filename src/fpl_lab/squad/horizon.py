"""Pure helper for a user-selected horizon of already ordered FPL gameweeks."""

from collections.abc import Sequence


def select_horizon(
    available_gameweeks: Sequence[int], start_gameweek: int, horizon: int
) -> tuple[int, ...]:
    """Select exactly horizon events from start; never invent future events."""
    if type(horizon) is not int or horizon < 1:
        raise ValueError("horizon must be a positive integer")
    if len(set(available_gameweeks)) != len(available_gameweeks):
        raise ValueError("gameweeks must be unique")
    if start_gameweek not in available_gameweeks:
        raise ValueError("start gameweek is unavailable")
    start_index = available_gameweeks.index(start_gameweek)
    result = tuple(available_gameweeks[start_index : start_index + horizon])
    if len(result) != horizon:
        raise ValueError("horizon exceeds available gameweeks")
    return result
