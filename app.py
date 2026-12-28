"""Read-only Streamlit overview of the latest verified local FPL snapshot."""

import os
from pathlib import Path

import pandas as pd
import streamlit as st

from fpl_lab.ui.snapshot_view import (
    SnapshotUnavailable,
    fixture_state,
    load_latest_snapshot,
    quality_summary,
    source_age_hours,
)
from fpl_lab.ui.text import TEXT

st.set_page_config(page_title="FPL Analytics Lab", layout="wide")

language = st.sidebar.selectbox("Jazyk / Language", ["Čeština", "English"], key="language")
text = TEXT["cs" if language == "Čeština" else "en"]
st.title("FPL Analytics Lab")
st.caption(text["subtitle"])

data_dir = Path(os.environ.get("FPL_LAB_DATA_DIR", str(Path(__file__).resolve().parent / "data")))
try:
    snapshot = load_latest_snapshot(data_dir)
    age = source_age_hours(snapshot.manifest)
except SnapshotUnavailable as exc:
    st.info(text.get(str(exc), text["invalid"]))
    st.stop()

tables = snapshot.tables
quality = quality_summary(snapshot)
teams = {int(row.id): row.name for row in tables["teams"].itertuples()}
positions = {int(row.id): row.singular_name_short for row in tables["positions"].itertuples()}
events = {int(row["id"]): row for row in tables["events"].to_dict("records")}
status_keys = {
    "a": "available",
    "d": "doubtful",
    "i": "injured",
    "s": "suspended",
    "u": "unavailable",
    "n": "not_available",
}


def player_status(value: object) -> str:
    key = status_keys.get(value)
    return text[key] if key else f"{text['unknown']} ({value})"


def gameweek(value: object) -> str:
    return text["unassigned"] if pd.isna(value) or value == 0 else f"GW{int(value)}"


def timestamp(value: object) -> str:
    return pd.Timestamp(value).strftime("%Y-%m-%d %H:%M UTC")


def translated_filter(column, label, options, format_func, key):
    """Recreate localized widgets on language changes while preserving their value."""
    state_key = f"_selected_{key}"
    previous = st.session_state.get(state_key)
    index = options.index(previous) if previous in options else 0
    result = column.selectbox(
        label, options, index=index, format_func=format_func, key=f"{key}_{language}"
    )
    st.session_state[state_key] = result
    return result


st.info(text["not_live"])
if age > 24:
    st.warning(text["stale"])

metrics = st.columns(4)
metrics[0].metric(text["season"], snapshot.manifest["season"])
metrics[1].metric(text["players_count"], quality["players"])
metrics[2].metric(text["teams_count"], quality["teams"])
metrics[3].metric(text["fixtures_count"], quality["fixtures"])
st.caption(text["season_note"])
st.caption(
    f"{text['data_times']} · {text['bootstrap_time']}: "
    f"{timestamp(snapshot.manifest['sources']['bootstrap']['fetched_at'])} · "
    f"{text['fixtures_time']}: {timestamp(snapshot.manifest['sources']['fixtures']['fetched_at'])}"
)
st.caption(f"[{text['source']}](https://fantasy.premierleague.com/api/)")

player_tab, fixture_tab, quality_tab = st.tabs(
    [text["players_tab"], text["fixtures_tab"], text["quality_tab"]]
)

with player_tab:
    st.caption(text["players_note"])
    search_col, team_col, position_col = st.columns([2, 1, 1])
    search = search_col.text_input(text["search"], key="player_search")
    team = translated_filter(
        team_col,
        text["team_filter"],
        [None, *sorted(teams, key=teams.get)],
        format_func=lambda value: text["all_teams"] if value is None else teams[value],
        key="player_team",
    )
    position = translated_filter(
        position_col,
        text["position_filter"],
        [None, *sorted(positions)],
        format_func=lambda value: (
            text["all_positions"] if value is None else text.get(positions[value], positions[value])
        ),
        key="player_position",
    )
    players = tables["players"].copy()
    if search:
        players = players[
            players["web_name"].fillna("").str.contains(search, case=False, regex=False)
        ]
    if team is not None:
        players = players[players["team"] == team]
    if position is not None:
        players = players[players["element_type"] == position]
    display = pd.DataFrame(
        {
            text["player"]: players["web_name"],
            text["club"]: players["team"].map(teams),
            text["position"]: players["element_type"].map(positions).map(lambda p: text.get(p, p)),
            text["price"]: players["now_cost"] / 10,
            text["status"]: players["status"].map(player_status),
            "xG": players["expected_goals"],
            "xA": players["expected_assists"],
            text["availability"]: players["chance_of_playing_next_round"],
        }
    )
    st.caption(f"{text['shown']}: {len(display)}")
    if display.empty:
        st.info(text["no_results"])
    else:
        st.dataframe(display, hide_index=True, width="stretch")

with fixture_tab:
    st.caption(text["fixtures_note"])
    event_col, team_col = st.columns(2)
    event_values = sorted(int(value) for value in tables["fixtures"]["event"].dropna().unique())
    if tables["fixtures"]["event"].isna().any():
        event_values.append(0)
    selected_event = translated_filter(
        event_col,
        text["event_filter"],
        [None, *event_values],
        format_func=lambda value: text["all_events"] if value is None else gameweek(value),
        key="fixture_event",
    )
    selected_team = translated_filter(
        team_col,
        text["team_filter"],
        [None, *sorted(teams, key=teams.get)],
        format_func=lambda value: text["all_teams"] if value is None else teams[value],
        key="fixture_team",
    )
    fixtures = tables["fixtures"].copy()
    if selected_event == 0:
        fixtures = fixtures[fixtures["event"].isna()]
    elif selected_event is not None:
        fixtures = fixtures[fixtures["event"] == selected_event]
    if selected_team is not None:
        fixtures = fixtures[
            (fixtures["team_h"] == selected_team) | (fixtures["team_a"] == selected_team)
        ]
    fixtures = fixtures.sort_values(["kickoff_time", "id"], na_position="last")
    rows = []
    for row in fixtures.to_dict("records"):
        event = None if pd.isna(row["event"]) else events.get(int(row["event"]))
        score = (
            "—"
            if pd.isna(row["team_h_score"]) or pd.isna(row["team_a_score"])
            else (f"{int(row['team_h_score'])}–{int(row['team_a_score'])}")
        )
        rows.append(
            {
                text["gameweek"]: gameweek(row["event"]),
                text["home"]: teams[row["team_h"]],
                text["away"]: teams[row["team_a"]],
                text["kickoff"]: text["unknown_time"]
                if pd.isna(row["kickoff_time"])
                else timestamp(row["kickoff_time"]),
                text["score"]: score,
                text["fixture_status"]: text[fixture_state(row, event)],
            }
        )
    st.caption(f"{text['shown']}: {len(rows)}")
    if not rows:
        st.info(text["no_results"])
    else:
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

with quality_tab:
    st.caption(text["quality_note"])
    first = st.columns(3)
    second = st.columns(3)
    for column, key in zip(
        first + second,
        (
            "missing_availability",
            "missing_xg",
            "missing_xa",
            "unassigned_fixtures",
            "unknown_kickoffs",
            "awaiting_review",
        ),
        strict=True,
    ):
        label = "awaiting_review_count" if key == "awaiting_review" else key
        column.metric(text[label], quality[key])
    st.caption(text["quality_explain"])
