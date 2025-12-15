import streamlit as st
import utils
import fastf1
from fastf1 import plotting
from f1analytics.core import get_session
from f1analytics.selectors import (
    select_year, select_event, select_session,
    select_lap_mode, load_session_cached, select_multiple_drivers,
)
from f1analytics.lap_telemetry import lap_telemetry
from f1analytics.race_telemetry import race_telemetry
from f1analytics.format import (weather_info, driver_lap_info, driver_session_info)
import copy
# --- Streamlit / plotting setup ---
st.set_page_config(page_title="F1 Telemetry", layout="wide")
plotting.setup_mpl(mpl_timedelta_support=True, color_scheme="fastf1")
st.title("F1 Telemetry Comparison")
if "Additional Lap Info" not in st.session_state:
    st.session_state["Additional Lap Info"] = False
if "Additional Race Info" not in st.session_state:
    st.session_state["Additional Race Info"] = False
if "race_telemetry_fig" not in st.session_state:
    st.session_state["race_telemetry_fig"] = None
if "telemetry_fig" not in st.session_state:
    st.session_state["telemetry_fig"] = None
# --- Select year, event, session, drivers ---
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
# --- Resolve which lap(s) to use ---
laps_all = session.laps.pick_drivers(drivers_selected)
lap = {}
if selected_lap and selected_lap > 0:
    # Explicit lap selected
    for drv in drivers_selected:
        driver_laps = laps_all.pick_drivers(drv)
        selected = driver_laps.pick_lap(selected_lap)
        if selected.empty:
            st.error(f"Driver {drv} has no lap {selected_lap}")
            st.stop()
        lap[drv] = selected.iloc[0]
    lap_desc = f"Lap {selected_lap}"
else:
    # Fall back to fastest lap
    for drv in drivers_selected:
        driver_laps = laps_all.pick_drivers(drv)
        fastest = driver_laps.pick_fastest()
        if fastest is None or fastest.empty:
            st.error(f"No valid lap found for driver {drv}")
            st.stop()
        lap[drv] = fastest
    lap_desc = "Fastest Lap"
race_container = st.container()
with race_container:
    race_clicked = st.button(
        "Race Telemetry",
        type="primary",
        width='stretch',
        key="btn_race",
    )
    # Load telemetry only once when button is clicked
    if race_clicked:
        with st.spinner("Loading full telemetry data..."):
            session.load(telemetry=True)
            st.session_state["race_loaded"] = True 
            st.session_state["Additional Race Info"] = True

    if st.session_state.get("Additional Race Info"):
        col1, col2, col3 = st.columns(3)

        with col1:
            show_sc = st.checkbox("Safety Car Periods", value=False)
        with col2:
            show_pit_stop = st.checkbox("Pit Stop", value=False)
        with col3:
            show_first_lap = st.checkbox("First Lap", value=False)
        info = [show_sc, show_pit_stop, show_first_lap]

        if st.session_state.get("race_loaded"):
            title = (
                f"{', '.join(drivers_selected)} | {event_name} {year} | "
                f"{session.name}"
            )
            race_fig = race_telemetry(session, drivers_selected, title, info)
            st.session_state["race_telemetry_fig"] = race_fig
    if st.session_state.get("race_telemetry_fig") is not None:
        st.plotly_chart(
            copy.deepcopy(st.session_state["race_telemetry_fig"]),
            width='stretch',
            key="race_telemetry_plot",
        )
if st.session_state.get("Additional Race Info"):
    with st.expander("Additional Race Information", expanded=False):
        st.subheader("Session Weather")
        with st.expander("Session Weather Information", expanded=False):
            st.subheader("Weather")
            weather = weather_info(session_data=session)
            if "Weather" in weather:
                st.info(weather["Weather"])
            else:
                for key, value in weather.items():
                    st.metric(label=key, value=value)

        st.subheader("Selected Drivers session Details")
        if drivers_selected:
            driver_info = driver_session_info(drivers_selected, session)
            for driver_code, info in driver_info.items():
                with st.expander(f"{driver_code} - ({info['Team']})"):
                    c1, c2 = st.columns(2)
                    for idx, (k, v) in enumerate(info.items()):
                        # Skip non-metric fields
                        if k in ["Driver", "Team"]:
                            continue
                        col = c1 if idx % 2 == 0 else c2
                        col.metric(label=k, value=v)
        else:
            st.caption("Select one or more drivers to see detailed lap info.")


lap_container = st.container()
with lap_container:
    lap_clicked = st.button(
        "Lap Telemetry",
        type="primary",
        width='stretch',
        key="btn_lap",
    )
    if lap_clicked:
        with st.spinner("Loading full telemetry data..."):
            session.load(telemetry=True)
            title = (
                f"{', '.join(drivers_selected)} | {event_name} {year} | "
                f"{session.name} | {lap_desc}"
            )
            lap_fig = lap_telemetry(session, lap, title)
            st.session_state["telemetry_fig"] = lap_fig
            st.session_state["Additional Lap Info"] = True
    lap_fig = st.session_state.get("telemetry_fig")
    if lap_fig is not None:
        st.plotly_chart(
            copy.deepcopy(lap_fig),
            width='stretch',
            key="lap_telemetry_plot",
        )
#additional lap info section
if st.session_state.get("Additional Lap Info"):
    with st.expander("Additional Lap & Driver Information", expanded=False):
        # Weather Info
        st.subheader("Session Weather")
        with st.expander("Session Weather Information", expanded=False):
            st.subheader("Weather")
            weather = weather_info(session_data=session)
            if "Weather" in weather:
                st.info(weather["Weather"])
            else:
                for key, value in weather.items():
                    st.metric(label=key, value=value)
        # Driver lap details
        st.subheader("Selected Drivers Lap Details")
        if drivers_selected:
            driver_info = driver_lap_info(drivers_selected, lap)
            for driver_code, info in driver_info.items():
                with st.expander(f"{driver_code} - ({info['Team']})"):
                    c1, c2 = st.columns(2)
                    for idx, (k, v) in enumerate(info.items()):
                        # Skip non-metric fields
                        if k in ["tirelife", "Driver", "Team"]:
                            continue
                        col = c1 if idx % 2 == 0 else c2
                        col.metric(label=k, value=v)
        else:
            st.caption("Select one or more drivers to see detailed lap info.")