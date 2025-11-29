import sys
from pathlib import Path

# Magic path fix
sys.path.append(str(Path(__file__).parent.parent))

import streamlit as st
from f1analytics.core import get_session
from f1analytics.plotting import plot_telemetry_comparison

st.set_page_config(page_title="F1 Stats", layout="wide")
st.title("F1 Comparison Tool")

col1, col2 = st.columns(2)
with col1:
    year = st.number_input("Year", 2018, 2025, 2025)
    gp = st.text_input("Round Number","1")
    session_type = st.selectbox("Session", ["R", "Q", "FP1", "FP2", "FP3", "S"])
with col2:
    driver1 = st.text_input("Driver 1", "VER")
    driver2 = st.text_input("Driver 2", "NOR")

if st.button("Load & Compare Laps"):
    with st.spinner("Downloading data... (first time only)"):
        session = get_session(year, gp, session_type)
        bestDriver1 = session.laps.pick_drivers(driver1).pick_fastest()
        bestDriver2 = session.laps.pick_drivers(driver2).pick_fastest()

        st.success(f"Loaded! {bestDriver1['Driver']} vs {bestDriver2['Driver']}")
        fig = plot_telemetry_comparison(session, bestDriver1, bestDriver2, f"{year} {gp} - {driver1} vs {driver2}")
        st.pyplot(fig)
