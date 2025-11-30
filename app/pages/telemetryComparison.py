# pages/telemetry_comparison.py
import streamlit as st
import utils
import fastf1
from fastf1 import plotting
from f1analytics.core import get_session

from f1analytics.selectors import (
    select_year, select_event, select_session,
    select_lap_mode, load_session_cached, select_multiple_drivers
)
from f1analytics.plotting import plot_telemetry_comparison

plotting.setup_mpl(mpl_timedelta_support=True, color_scheme='fastf1')

st.set_page_config(page_title="F1 Telemetry Comparison", layout="wide")
st.title("F1 Telemetry Comparison - Fully Dynamic")

# Select year, event, session, drivers
col1, col2, col3, col4 = st.columns(4)
with col1:
    year = select_year()
with col2:
    event_name = select_event(year)
with col3:
    session_key = select_session(year, event_name)

session = load_session_cached(year, event_name, session_key)
session.load(telemetry=False)

drivers_selected = select_multiple_drivers(session)

with col4:
    selected_lap = select_lap_mode(session, drivers_selected )
    print("selected lap:",selected_lap)

# Compare telemetry button
if st.button("Compare Telemetry", type="primary", use_container_width=True):
    with st.spinner("Loading full telemetry data..."):
        session.load(telemetry=True, laps=True)

        # Correct driver selection
        laps_all = session.laps.pick_drivers(drivers_selected)

        lap = {}
        if selected_lap and selected_lap > 0:
            for driver in drivers_selected:
                driver_laps = laps_all.pick_driver(driver)
                selected = driver_laps.pick_lap(selected_lap)
                if selected.empty:
                    st.error(f"Driver {driver} has no lap {selected_lap}")
                    st.stop()
                lap[driver] = selected.iloc[0]
            lap_desc = f"Lap {selected_lap}"
        else:
            for driver in drivers_selected:
                driver_laps = laps_all.pick_driver(driver)
                fastest = driver_laps.pick_fastest()
                if fastest is None or fastest.empty:
                    st.error(f"No valid lap found for driver {driver}")
                    st.stop()
                lap[driver] = fastest
            lap_desc = "Fastest Lap"

        # Get telemetry
        tel = {driver: lp.get_telemetry().add_distance() for driver, lp in lap.items()}

        # Build title properly
        title = f"{', '.join(drivers_selected)} | {event_name} {year} | {session.name} | {lap_desc}"

        fig = plot_telemetry_comparison(session, lap, title)
        st.pyplot(fig)
        st.success("Telemetry comparison complete!")