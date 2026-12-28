"""Offline Streamlit flows using synthetic data, never the developer's local snapshot."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from fpl_lab.ingestion import snapshot

APP = Path(__file__).resolve().parents[1] / "app.py"


@pytest.fixture
def example_snapshot(tmp_path, monkeypatch):
    now = datetime.now(UTC)
    bootstrap = {
        "elements": [
            {
                "id": 1,
                "web_name": "Alpha",
                "team": 1,
                "element_type": 1,
                "now_cost": 45,
                "status": "a",
                "expected_goals": "0.00",
                "expected_assists": "0.10",
                "chance_of_playing_next_round": None,
            },
            {
                "id": 2,
                "web_name": "Beta",
                "team": 2,
                "element_type": 2,
                "now_cost": 75,
                "status": "i",
                "expected_goals": "1.50",
                "expected_assists": "0.00",
                "chance_of_playing_next_round": 0,
            },
        ],
        "teams": [
            {"id": 1, "name": "Home FC", "short_name": "HOM"},
            {"id": 2, "name": "Away FC", "short_name": "AWY"},
        ],
        "events": [
            {
                "id": 1,
                "name": "GW1",
                "deadline_time": (now - timedelta(days=5)).isoformat(),
                "finished": True,
                "data_checked": True,
            },
            {
                "id": 2,
                "name": "GW2",
                "deadline_time": (now + timedelta(days=1)).isoformat(),
                "finished": False,
                "data_checked": False,
            },
        ],
        "element_types": [
            {"id": 1, "singular_name_short": "GKP"},
            {"id": 2, "singular_name_short": "DEF"},
        ],
    }
    fixtures = [
        {
            "id": 1,
            "event": 1,
            "kickoff_time": (now - timedelta(days=4)).isoformat(),
            "team_h": 1,
            "team_a": 2,
            "team_h_score": 0,
            "team_a_score": 0,
            "finished": True,
            "finished_provisional": True,
        },
        {
            "id": 2,
            "event": 2,
            "kickoff_time": (now + timedelta(days=2)).isoformat(),
            "team_h": 2,
            "team_a": 1,
            "team_h_score": None,
            "team_a_score": None,
            "finished": False,
            "finished_provisional": False,
        },
        {
            "id": 3,
            "event": None,
            "kickoff_time": None,
            "team_h": 1,
            "team_a": 2,
            "team_h_score": None,
            "team_a_score": None,
            "finished": False,
            "finished_provisional": False,
        },
    ]

    def fake_fetch(name):
        return json.dumps(bootstrap if name == "bootstrap" else fixtures).encode(), (
            datetime.now(UTC).isoformat()
        )

    monkeypatch.setattr(snapshot, "fetch_json", fake_fetch)
    path, _ = snapshot.refresh_snapshot(tmp_path, "2026-27", max_age_minutes=0)
    monkeypatch.setenv("FPL_LAB_DATA_DIR", str(tmp_path))
    return path


def test_empty_snapshot_has_actionable_state(tmp_path, monkeypatch):
    monkeypatch.setenv("FPL_LAB_DATA_DIR", str(tmp_path))
    app = AppTest.from_file(str(APP)).run(timeout=60)
    assert not app.exception
    assert app.title[0].value == "FPL Analytics Lab"
    assert "žádný uložený snapshot" in app.info[0].value
    assert not app.dataframe


def test_languages_and_player_and_fixture_filters(example_snapshot):
    app = AppTest.from_file(str(APP)).run(timeout=60)
    assert not app.exception
    assert [tab.label for tab in app.tabs] == ["Hráči", "Zápasy", "Kvalita dat"]
    assert len(app.dataframe[0].value) == 2
    assert pd.isna(app.dataframe[0].value.loc[0, "Dostupnost (%)"])
    assert app.dataframe[0].value.loc[1, "Dostupnost (%)"] == 0

    app.selectbox(key="player_team_Čeština").select("Home FC").run(timeout=60)
    app.text_input(key="player_search").set_value("Alpha").run(timeout=60)
    assert len(app.dataframe[0].value) == 1
    assert app.dataframe[0].value.iloc[0]["Hráč"] == "Alpha"

    app.selectbox(key="language").select("English").run(timeout=60)
    assert not app.exception
    assert [tab.label for tab in app.tabs] == ["Players", "Fixtures", "Data quality"]
    assert app.dataframe[0].value.iloc[0]["Player"] == "Alpha"
    assert app.selectbox(key="player_team_English").value == 1
    assert app.selectbox(key="player_position_English").options[0] == "All positions"
    app.selectbox(key="fixture_event_English").select("GW1").run(timeout=60)
    fixtures = app.dataframe[1].value
    assert len(fixtures) == 1 and fixtures.iloc[0]["Fixture status"] == "Checked by FPL"

    app.selectbox(key="fixture_event_English").select("Unassigned").run(timeout=60)
    fixtures = app.dataframe[1].value
    assert len(fixtures) == 1 and fixtures.iloc[0]["Kick-off (UTC)"] == "Unknown"


def test_corrupt_snapshot_is_reported_without_fake_data(example_snapshot):
    with (example_snapshot / "players.parquet").open("ab") as handle:
        handle.write(b"damaged")
    app = AppTest.from_file(str(APP)).run(timeout=60)
    assert not app.exception
    assert "nepodařilo ověřit" in app.info[0].value
    assert not app.dataframe
