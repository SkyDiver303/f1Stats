import streamlit as st
import fastf1
from datetime import datetime
import pandas as pd
from functools import reduce

#catch data for 1 hour to reduce repeated API calls
@st.cache_data(ttl=3600)
def get_schedule_cached(year: int):
    return fastf1.get_event_schedule(year, include_testing=False)


@st.cache_data(ttl=3600)
def load_session_cached(year: int, event_name: str, session_key) -> fastf1.core.Session:
    event = fastf1.get_event(year, event_name)
    return event.get_session(session_key)

# year selector
def select_year(default_latest: bool = True):
    current_year = datetime.now().year
    years = list(range(2018, current_year + 1))
    idx = len(years) - 1 if default_latest else 0
    return st.selectbox("Year", years, index=idx, key="year")


def select_event(year: int):
    schedule = get_schedule_cached(year)
    completed = schedule[schedule['EventDate'] < datetime.now()].copy()
    if completed.empty:
        st.error("No completed events this year yet.")
        st.stop()

    completed = completed.sort_values('EventDate', ascending=False)
    event_names = completed['EventName'].tolist()

    return st.selectbox(
        "Grand Prix",
        options=event_names,
        index=0,
        key="event"
    )

# select available session 
def select_session(year: int, event_name: str):
    event = fastf1.get_event(year, event_name)

    session_labels = {
        'R': 'Race', 'Q': 'Qualifying', 'S': 'Sprint', 'SQ': 'Sprint Qualifying',
        'FP1': 'Practice 1', 'FP2': 'Practice 2', 'FP3': 'Practice 3',
        1: 'Practice 1', 2: 'Practice 2', 3: 'Practice 3', 4: 'Qualifying', 5: 'Race'
    }

    available = []
    for abbr in ['R', 'Q', 'S', 'SQ', 'FP1', 'FP2', 'FP3']:
        if getattr(event, f"Session{abbr}", None):
            available.append(abbr)
    if not available:
        for i in range(1, 6):
            if getattr(event, f"Session{i}", None):
                available.append(i)

    if not available:
        st.error("No sessions found.")
        st.stop()

    default = next((s for s in ['R', 'S', 'Q', 5, 4] if s in available), available[0])

    return st.selectbox(
        "Session",
        options=available,
        format_func=lambda x: session_labels.get(x, f"Session {x}"),
        index=available.index(default),
        key="session"
    )

#select 2 drivers
def selectTwoDrivers(session: fastf1.core.Session, driver1_default="VER", driver2_default="LEC"):
    drivers = sorted(session.laps['Driver'].dropna().unique().tolist())
    if not drivers:
        st.error("No drivers found in this session.")
        st.stop()

    col1, col2 = st.columns(2)
    with col1:
        d1 = st.selectbox("Driver 1", drivers, index=drivers.index(driver1_default) if driver1_default in drivers else 0)
    with col2:
        d2 = st.selectbox("Driver 2", drivers, index=drivers.index(driver2_default) if driver2_default in drivers else 0)

    return d1, d2

def select_multiple_drivers(
    session: fastf1.core.Session,
    default_drivers=None,
    min_selections=1,
    label="Select Drivers",
    key="multi_drivers"
):
    drivers = sorted(session.laps['Driver'].dropna().unique().tolist())
    
    if not drivers:
        st.error("No drivers found in this session.")
        st.stop()


    if default_drivers is None:
        default = drivers[:2] if len(drivers) >= 2 else drivers
    else:
        default = [d for d in default_drivers if d in drivers]
        if len(default) < min_selections and drivers:
            needed = min_selections - len(default)
            extra = [d for d in drivers if d not in default][:needed]
            default.extend(extra)

    selected = st.multiselect(
        label,
        options=drivers,
        default=default,
        key=key
    )

    if len(selected) < min_selections:
        st.warning(f"Please select at least {min_selections} driver(s).")
        st.stop()

    return selected

# select lap
def select_lap_mode(session: fastf1.core.Session, drivers_selected):
    laps = {}
    for i in drivers_selected:
        if session.laps.pick_driver(i).empty:
            st.error(f"No laps found for driver {i}.")
            st.stop()
        else:
            laps[i] = session.laps.pick_driver(i)

    def valid_laps(laps):
        valid = laps[laps['LapTime'].notna() & (laps['LapTime'] < pd.Timedelta(minutes=10))]
        return sorted(valid['LapNumber'].dropna().astype(int).unique().tolist())

    def commonLaps(*laps_lists):
        sets = [set(valid_laps(l)) for l in laps_lists]
        return sorted(reduce(set.intersection, sets))
    
    common_laps = commonLaps(laps[i])

    mode = st.radio("Lap Selection", ["Fastest Lap", "Specific Lap"], horizontal=True, key="lap_mode")

    if mode == "Specific Lap":
        if not common_laps:
            st.warning("No common lap numbers found.")
            return None
        return st.selectbox("Lap Number", common_laps, key="lap_number")
    return None

