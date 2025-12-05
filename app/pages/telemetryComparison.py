# pages/telemetry_comparison.py
import streamlit as st
import utils
import fastf1
from fastf1 import plotting
from f1analytics.core import get_session
from f1analytics.selectors import (
    select_year, select_event, select_session,
    select_lap_mode, load_session_cached, select_multiple_drivers,
)
from f1analytics.plotting import (plot_telemetry_comparison)
from f1analytics.race_telemetry_comparison import (race_telemetry_comparison)
from f1analytics.format import (weather_info, driver_lap_info,)

plotting.setup_mpl(mpl_timedelta_supporti=True, color_scheme='fastf1')

# --- Initialize session state ---
if "Additional Info" not in st.session_state:
    st.session_state["Additional Info"] = False
if "telemetry_fig" not in st.session_state:
    st.session_state["telemetry_fig"] = None

st.set_page_config(page_title="F1 Telemetry Comparison", layout="wide")
st.title("F1 Telemetry Comparison")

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
    selected_lap = select_lap_mode(session, drivers_selected)
    print("selected lap:", selected_lap)

laps_all = session.laps.pick_drivers(drivers_selected)
lap = {}
if selected_lap and selected_lap > 0:
    for i in drivers_selected:
        driver_laps = laps_all.pick_drivers(i)
        selected = driver_laps.pick_lap(selected_lap)
        if selected.empty:
            st.error(f"Driver {i} has no lap {selected_lap}")
            st.stop()
        lap[i] = selected.iloc[0]
    lap_desc = f"Lap {selected_lap}"
else:
    for i in drivers_selected:
        driver_laps = laps_all.pick_drivers(i)
        fastest = driver_laps.pick_fastest()
        if fastest is None or fastest.empty:
            st.error(f"No valid lap found for driver {i}")
            st.stop()
        lap[i] = fastest
    lap_desc = "Fastest Lap"

#race telemetry comparison
if st.button("Compare Race Telemetry", type="primary", use_container_width=True):
    with st.spinner("Loading full telemetry data..."):
        session.load(telemetry=True)
        title = f"{', '.join(drivers_selected)} | {event_name} {year} | {session.name}"
        st.session_state["race_telemetry_fig"] = race_telemetry_comparison(session, drivers_selected, title)
      


# lap telemetery comparison button
if st.button("Lap Telemetry", type="primary", use_container_width=True):
    with st.spinner("Loading full telemetry data..."):
        session.load(telemetry=True)
        title = f"{', '.join(drivers_selected)} | {event_name} {year} | {session.name} | {lap_desc}"
        st.session_state["telemetry_fig"] = plot_telemetry_comparison(session, lap, title)
        st.session_state["Additional Info"] = True
        st.rerun()  

# graph
if st.session_state.get("telemetry_fig") is not None:
    st.plotly_chart(st.session_state["telemetry_fig"], use_container_width=True)
    st.caption("Hover over the graph to compare values at any point - Drag to zoom - Double-click to reset")

# Additional Info 
if st.session_state.get("Additional Info"):
    with st.expander("Additional Lap & Driver Information", expanded=False):
        st.subheader("Selected Drivers Lap Details")
        with st.expander(f"Session Weather Information", expanded=False):
            st.subheader("Weather")
            weather = weather_info(session_data=session)
            if "Weather" in weather:
                st.info(weather["Weather"])
            else:
                for key, value in weather.items():
                    st.metric(label=key, value=value)

        st.subheader("Selected Drivers Lap Details")
        if drivers_selected:                              
            driver_info = driver_lap_info(drivers_selected, lap)
            for driver_code, info in driver_info.items():
                with st.expander(f"{driver_code} - ({info['Team']})"):
                    c1, c2 = st.columns(2)
                    for i, (k, v) in enumerate(info.items()):
                        col = c1 if i % 2 == 0 else c2
                        if k in ["tirelife", "Driver", "Team"]:
                            continue
                        col.metric(label=k, value=v)
        else:
            st.caption("Select one or more drivers to see detailed lap info.")

