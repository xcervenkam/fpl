"""Streamlit startup smoke test; requires installed project dependencies."""

from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_starter_app_renders():
    root = Path(__file__).resolve().parents[1]
    app = AppTest.from_file(str(root / "app.py")).run(timeout=15)
    assert not app.exception
    assert app.title[0].value == "FPL Analytics Lab"
