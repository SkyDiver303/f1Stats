import streamlit as st
from utils import *
from f1analytics.core import get_session
from f1analytics.plotting import plot_telemetry_comparison

st.set_page_config(page_title="Telemetry Comparison", layout="wide")
st.title("Telemetry Comparison")

col1, col2, col3 = st.columns(3)
with col1:
    year = st.number_input("Year", 2018, 2025, 2025)
    gp = st.text_input("Grand Prix Number", "1")
    session_type = st.selectbox("Session", ["R", "Q", "FP1", "FP2", "FP3"])
with col2:
    driver1 = st.text_input("Driver 1", "VER")
    driver2 = st.text_input("Driver 2", "NOR")
with col3:
    lapNumber = st.number_input("Lap Number (0 for fastest)", 0, 100, 0)
    fastestLapOnly = st.checkbox("Compare Fastest Laps Only", value=True)

if lapNumber > 0 and fastestLapOnly:
    st.warning("Lap number is set above 0, so fastest-lap-only mode has been disabled.")
    fastestLapOnly = False

if st.button("Compare Lapscahe Laps"):
    with st.spinner("Loading data..."):
        session = get_session(year, gp, session_type)
        session.load(telemetry=True)  # This is crucial!

        # Use pick_drivers() instead of pick_driver() - fixes the warning
        laps_d1 = session.laps.pick_drivers(driver1)   # ← Fixed
        laps_d2 = session.laps.pick_drivers(driver2)   # ← Fixed

        if laps_d1.empty or laps_d2.empty:
            st.error(f"One or both drivers ({driver1}, {driver2}) not found or no laps recorded.")
            st.stop()

        # Safely get the desired lap
        if lapNumber > 0 and not fastestLapOnly:
            lap1 = laps_d1.pick_lap(lapNumber)
            lap2 = laps_d2.pick_lap(lapNumber)

            if lap1.empty or lap2.empty:
                st.error(f"Lap {lapNumber} not found for one or both drivers.")
                st.stop()

            lap1 = lap1.squeeze()  # converts single-row DataFrame → Lap object
            lap2 = lap2.squeeze()
        else:
            lap1 = laps_d1.pick_fastest()   # returns a single Lap directly
            lap2 = laps_d2.pick_fastest()

            if lap1 is None or lap2 is None:
                st.error("No valid fastest lap found with telemetry.")
                st.stop()

        # Final safety check
        if not hasattr(lap1, 'get_telemetry') or not hasattr(lap2, 'get_telemetry'):
            st.error("Telemetry not available. Try a different session (e.g. Q or R).")
            st.stop()

        lap_desc = f"Lap {lapNumber}" if (lapNumber > 0 and not fastestLapOnly) else "Fastest Lap"
        title = f"{driver1} vs {driver2} • {year} Round {gp} {session.name} • {lap_desc}"

        fig = plot_telemetry_comparison(session, lap1, lap2, title)
        st.pyplot(fig)