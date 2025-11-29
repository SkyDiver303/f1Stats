# pages/telemetry_comparison.py
import streamlit as st
import fastf1
from fastf1 import plotting
import pandas as pd
from datetime import datetime
from f1analytics.plotting import plot_telemetry_comparison

# --------------------------------------------------------------
# Caching
# --------------------------------------------------------------
@st.cache_data(ttl=3600, show_spinner="Loading F1 schedule...")
def get_schedule(year: int):
    return fastf1.get_event_schedule(year, include_testing=False)

@st.cache_data(ttl=3600)
def load_session(year: int, event_name: str, session_abbr: str):
    event = fastf1.get_event(year, event_name)      # works with full name!
    session = event.get_session(session_abbr)
    return session

# --------------------------------------------------------------
# Plotting setup
# --------------------------------------------------------------
plotting.setup_mpl(mpl_timedelta_support=True, color_scheme='fastf1')

st.set_page_config(page_title="F1 Telemetry Comparison", layout="wide")
st.title("F1 Telemetry Comparison – Fully Dynamic")

# --------------------------------------------------------------
# 1. YEAR
# --------------------------------------------------------------
current_year = datetime.now().year
years = list(range(2018, current_year + 1))
selected_year = st.sidebar.selectbox("Year", years, index=len(years)-1)  # latest by default

# --------------------------------------------------------------
# 2. SCHEDULE + COMPLETED EVENTS
# --------------------------------------------------------------
schedule = get_schedule(selected_year)

# Keep only events that have already happened
completed = schedule[schedule['EventDate'] < datetime.now()].copy()
if completed.empty:
    st.error(f"No completed events yet in {selected_year}.")
    st.stop()

# Sort newest first
completed = completed.sort_values('EventDate', ascending=False)

event_names = completed['EventName'].tolist()          # e.g. "São Paulo Grand Prix"
selected_event_name = st.sidebar.selectbox(
    "Grand Prix",
    options=event_names,
    index=0
)

# --------------------------------------------------------------
# 3. AVAILABLE SESSIONS (R, Q, S, SQ, FP1…)
# --------------------------------------------------------------
event = fastf1.get_event(selected_year, selected_event_name)

session_labels = {
    'R':  'Race',
    'Q':  'Qualifying',
    'S':  'Sprint',
    'SQ': 'Sprint Qualifying',
    'FP1':'Practice 1',
    'FP2':'Practice 2',
    'FP3':'Practice 3',
    1:    'Practice 1',   # ← for old Session1
    2:    'Practice 2',
    3:    'Practice 3',
    4:    'Qualifying',
    5:    'Race',
}

# Build list of available sessions (supports both formats)
available_sessions = []

# Modern format: R, Q, S, SQ, FP1, etc.
for abbr in ['R', 'Q', 'S', 'SQ', 'FP1', 'FP2', 'FP3']:
    if getattr(event, f"Session{abbr}", None) is not None:
        available_sessions.append(abbr)

# Old format: Session1, Session2, ..., Session5 → map to 1,2,3,4,5
if not available_sessions:
    for i in range(1, 6):
        if getattr(event, f"Session{i}", None) is not None:
            available_sessions.append(i)   # ← use integer!

if not available_sessions:
    st.error(f"No sessions found for {selected_event_name} {selected_year}")
    st.stop()

# Choose default (Race > Sprint > Quali > first available)
default_session = None
for key in ['R', 'S', 'Q', 5, 4]:  # 5 = Race, 4 = Quali in old format
    if key in available_sessions:
        default_session = key
        break
if default_session is None:
    default_session = available_sessions[0]

selected_session_key = st.sidebar.selectbox(
    "Session",
    options=available_sessions,
    format_func=lambda x: session_labels.get(x, f"Session {x}"),
    index=available_sessions.index(default_session)
)

# --------------------------------------------------------------
# 4. LOAD SESSION – NOW WORKS WITH BOTH FORMATS
# --------------------------------------------------------------
@st.cache_data(ttl=3600)
def load_session_safe(year: int, event_name: str, session_key):
    event = fastf1.get_event(year, event_name)
    # This handles BOTH strings AND integers correctly!
    return event.get_session(session_key)

with st.spinner("Loading session..."):
    session = load_session_safe(selected_year, selected_event_name, selected_session_key)
    session.load(telemetry=False, weather=False, messages=False)

# --------------------------------------------------------------
# 5. DRIVERS – NOW SAFE (session exists!)
# --------------------------------------------------------------
if session.laps.empty:
    st.error("No lap data found in this session.")
    st.stop()

drivers = sorted(session.laps['Driver'].dropna().unique().tolist())

if len(drivers) < 2:
    st.error("Not enough drivers with laps in this session.")
    st.stop()

col1, col2 = st.columns(2)
with col1:
    driver1 = st.selectbox(
        "Driver 1",
        options=drivers,
        index=drivers.index("VER") if "VER" in drivers else 0
    )
with col2:
    driver2 = st.selectbox(
        "Driver 2",
        options=drivers,
        index=drivers.index("LEC") if "LEC" in drivers else 0
    )

# --------------------------------------------------------------
# 6. LAP SELECTION (common valid laps)
# --------------------------------------------------------------
laps1 = session.laps.pick_drivers(driver1)
laps2 = session.laps.pick_drivers(driver2)

def get_valid_laps(laps):
    valid = laps[laps['LapTime'].notna() & (laps['LapTime'] < pd.Timedelta(minutes=10))]
    return sorted(valid['LapNumber'].dropna().astype(int).unique().tolist())

common_laps = sorted(set(get_valid_laps(laps1)) & set(get_valid_laps(laps2)))

lap_mode = st.radio("Compare", ["Fastest Lap", "Specific Lap Number"], horizontal=True)

if lap_mode == "Specific Lap Number":
    if not common_laps:
        st.warning("No common completed laps found between these drivers.")
        selected_lap = None
    else:
        selected_lap = st.selectbox("Lap Number", options=common_laps)
else:
    selected_lap = None

# --------------------------------------------------------------
# 7. COMPARE BUTTON – FULL TELEMETRY LOAD
# --------------------------------------------------------------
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

        title = f"{driver1} vs {driver2} | {selected_event_name} {selected_year} | {session_labels.get(selected_session_key, selected_session_key)} | {lap_desc}"

        fig = plot_telemetry_comparison(session, lap1, lap2, title)
        st.pyplot(fig)
        st.success("Telemetry comparison complete!")