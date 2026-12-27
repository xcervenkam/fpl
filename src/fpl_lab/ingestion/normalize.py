"""Validate and normalize snapshot tables without network or Streamlit state."""

import math
import re
from datetime import datetime

import pandas as pd

FIELDS = {
    "players": ["id", "web_name", "team", "element_type", "now_cost", "status"],
    "teams": ["id", "name", "short_name"],
    "events": ["id", "name", "deadline_time", "finished", "data_checked"],
    "positions": ["id", "singular_name_short"],
    "fixtures": [
        "id", "event", "kickoff_time", "team_h", "team_a", "team_h_score",
        "team_a_score", "finished", "finished_provisional",
    ],
}
OPTIONAL_PLAYER_NUMERIC = ["expected_goals", "expected_assists", "chance_of_playing_next_round"]


def normalize_snapshot(bootstrap: dict, fixtures: list, season: str) -> dict[str, pd.DataFrame]:
    """Build validated tables; missing optional fields remain missing, never zero."""
    if not isinstance(season, str) or not re.fullmatch(r"\d{4}-\d{2}", season):
        raise ValueError("season must use YYYY-YY format")
    if int(season[:4]) % 100 != (int(season[-2:]) - 1) % 100:
        raise ValueError("season must span consecutive years")
    if not isinstance(bootstrap, dict) or not isinstance(fixtures, list):
        raise ValueError("Unexpected bootstrap or fixtures root type")
    sources = {
        "players": bootstrap.get("elements"),
        "teams": bootstrap.get("teams"),
        "events": bootstrap.get("events"),
        "positions": bootstrap.get("element_types"),
        "fixtures": fixtures,
    }
    tables = {}
    for name, rows in sources.items():
        if not isinstance(rows, list) or not rows or any(not isinstance(row, dict) for row in rows):
            raise ValueError(f"{name} must be a non-empty list of objects")
        for field in FIELDS[name]:
            if any(field not in row for row in rows):
                raise ValueError(f"{name}.{field} is missing")
        for field in ("id",):
            if any(type(row[field]) is not int or row[field] <= 0 for row in rows):
                raise ValueError(f"{name}.{field} must contain positive integer IDs")
        integer_fields = {
            "players": ("team", "element_type", "now_cost"),
            "fixtures": ("team_h", "team_a"),
        }.get(name, ())
        for field in integer_fields:
            if any(type(row[field]) is not int or row[field] < 0 for row in rows):
                raise ValueError(f"{name}.{field} must contain non-negative integers")
        if name == "fixtures":
            for row in rows:
                for field in ("event", "team_h_score", "team_a_score"):
                    value = row[field]
                    if value is not None and (type(value) is not int or value < 0):
                        raise ValueError(f"fixtures.{field} must be a non-negative integer or null")
                for field in ("finished", "finished_provisional"):
                    if type(row[field]) is not bool:
                        raise ValueError(f"fixtures.{field} must be a boolean")
                if row["finished"] and (row["team_h_score"] is None or row["team_a_score"] is None):
                    raise ValueError("finished fixture has missing score")
        if name == "events":
            for row in rows:
                if any(type(row[field]) is not bool for field in ("finished", "data_checked")):
                    raise ValueError("events.finished and data_checked must be booleans")
        frame = pd.DataFrame(rows).reindex(
            columns=FIELDS[name] + (OPTIONAL_PLAYER_NUMERIC if name == "players" else [])
        )
        if frame["id"].isna().any() or frame["id"].duplicated().any():
            raise ValueError(f"{name}.id contains missing or duplicate values")
        frame.insert(0, "season", season)
        tables[name] = frame

    players, matches = tables["players"], tables["fixtures"]
    for name, frame, column, target in (
        ("players", players, "team", "teams"),
        ("players", players, "element_type", "positions"),
        ("fixtures", matches, "team_h", "teams"),
        ("fixtures", matches, "team_a", "teams"),
        ("fixtures", matches, "event", "events"),
    ):
        values = frame[column].dropna()
        if (column != "event" and frame[column].isna().any()) or not values.isin(
            tables[target]["id"]
        ).all():
            raise ValueError(f"{name}.{column} has invalid references")
    if (matches["team_h"] == matches["team_a"]).any():
        raise ValueError("fixture has the same home and away team")
    for column in ("event", "team_h_score", "team_a_score"):
        matches[column] = matches[column].astype("Int64")
    for column in OPTIONAL_PLAYER_NUMERIC:
        original = players[column]
        if any(isinstance(value, bool) for value in original.dropna()):
            raise ValueError(f"players.{column} has invalid boolean values")
        converted = pd.to_numeric(original, errors="coerce")
        if (
            (original.notna() & converted.isna()).any()
            or (converted.dropna() < 0).any()
            or not converted.dropna().map(math.isfinite).all()
        ):
            raise ValueError(f"players.{column} has invalid numeric values")
        players[column] = converted
    if (players["chance_of_playing_next_round"].dropna() > 100).any():
        raise ValueError("players.chance_of_playing_next_round exceeds 100")
    for name, frame, column in (
        ("events", tables["events"], "deadline_time"),
        ("fixtures", matches, "kickoff_time"),
    ):
        original = frame[column]
        for value in original.dropna():
            try:
                if not isinstance(value, str) or datetime.fromisoformat(value).utcoffset() is None:
                    raise ValueError("timezone missing")
            except ValueError as exc:
                raise ValueError(f"{name}.{column} requires timezone-aware timestamps") from exc
        converted = pd.to_datetime(original, utc=True, errors="coerce")
        if (original.notna() & converted.isna()).any() or (
            name == "events" and converted.isna().any()
        ):
            raise ValueError(f"{name}.{column} has invalid timestamps")
        frame[column] = converted
    return tables
