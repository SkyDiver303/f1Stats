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

# In your Streamlit page
if st.button("Compare Laps"):
    with st.spinner("Loading session and telemetry..."):
        session = get_session(year, int(gp), session_type)
        session.load(telemetry=True, weather=False, messages=False)  # Important!

        laps1 = session.laps.pick_drivers(driver1)
        laps2 = session.laps.pick_drivers(driver2)

        if laps1.empty or laps2.empty:
            st.error(f"Driver {driver1} or {driver2} not found or has no laps.")
            st.stop()

        # Get the lap safely
        if lapNumber > 0:
            lap1 = laps1.pick_lap(lapNumber)
            lap2 = laps2.pick_lap(lapNumber)
            if lap1.empty or lap2.empty:
                st.error(f"Lap {lapNumber} not recorded for one/both drivers.")
                st.stop()
            lap1, lap2 = lap1.squeeze(), lap2.squeeze()
            lap_desc = f"Lap {lapNumber}"
        else:
            lap1 = laps1.pick_fastest()
            lap2 = laps2.pick_fastest()
            if lap1 is None or lap2 is None:
                st.error("No fastest lap with telemetry found. Try a Race or Qualifying session.")
                st.stop()
            lap_desc = "Fastest Lap"

        # Final check
        if lap1.telemetry is None or lap2.telemetry is None:
            st.error("Telemetry not available for these laps. Try Race (R) or Qualifying (Q).")
            st.stop()

        title = f"{driver1} vs {driver2} | {year} Round {gp} {session.name} | {lap_desc}"

        fig = plot_telemetry_comparison(session, lap1, lap2, title)
        st.pyplot(fig)