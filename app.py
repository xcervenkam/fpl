"""Minimal entry point. Analytics and data retrieval are not implemented yet."""

import streamlit as st

from fpl_lab import __version__

st.set_page_config(page_title="FPL Analytics Lab", layout="wide")
st.title("FPL Analytics Lab")
st.caption(f"Starter skeleton · v{__version__}")
st.info("Datová a predikční vrstva zatím není implementována. Nejsou zobrazeny živé predikce.")
