# pages/telemetry_comparison.py
import streamlit as st
import utils
import fastf1
from fastf1 import plotting
from f1analytics.core import get_session

from f1analytics.selectors import (
    select_year, select_event, select_session,
    selectTwoDrivers, select_lap_mode, load_session_cached, select_multiple_drivers
)
from f1analytics.plotting import plot_telemetry_comparison

plotting.setup_mpl(mpl_timedelta_support=True, color_scheme='fastf1')

st.set_page_config(page_title="F1 Telemetry Comparison", layout="wide")
st.title("F1 Telemetry Comparison - Fully Dynamic")


col1, col2, col3, col4 = st.columns(4)
with col1:
    year = select_year()
with col2:
    event_name = select_event(year)
with col3:
    session_key = select_session(year, event_name)


session = load_session_cached(year, event_name, session_key)
session.load(telemetry=False)

#new code
drivers_selected = select_multiple_drivers(session)
print("hello",drivers_selected)

driver1, driver2 = selectTwoDrivers(session)

with col4:
    selected_lap = select_lap_mode(session, driver1, driver2)

if st.button("Compare Telemetry", type="primary", use_container_width=True): 
    with st.spinner("Loading full telemetry data..."):
        session.load(telemetry=True, laps=True)  # Full load now

        d1 = session.laps.pick_drivers(driver1)
        d2 = session.laps.pick_drivers(driver2)

        if selected_lap:
            lap1 = d1.pick_lap(selected_lap)
            lap2 = d2.pick_lap(selected_lap)
            if lap1.empty or lap2.empty:
                st.error(f"One driver did not complete lap {selected_lap}.")
                st.stop()
            lap1, lap2 = lap1.squeeze(), lap2.squeeze()
            lap_desc = f"Lap {selected_lap}"
        else:
            lap1 = d1.pick_fastest()
            lap2 = d2.pick_fastest()
            if lap1 is None or lap2 is None:
                st.error("No fastest lap with telemetry found.")
                st.stop()
            lap_desc = "Fastest Lap"

        # Final telemetry check
        tel1 = lap1.get_telemetry()
        tel2 = lap2.get_telemetry()
        if tel1.empty or tel2.empty:
            st.error("Telemetry not available. Try Race or Qualifying session.")
            st.stop()

        title = f"{driver1} vs {driver2} | {event_name} {year} | {session} | {lap_desc}"

        fig = plot_telemetry_comparison(session, lap1, lap2, title)
        st.pyplot(fig)
        st.success("Telemetry comparison complete!")