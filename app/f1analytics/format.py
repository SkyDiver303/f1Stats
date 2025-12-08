import matplotlib.pyplot as plt
from fastf1 import plotting
import fastf1 as ff1
import pandas as pd

#Weather information extraction
def weather_info(session_data):
    info = {}
    if (
        hasattr(session_data, "weather_data")
        and session_data.weather_data is not None
        and not session_data.weather_data.empty
    ):
        latest = session_data.weather_data.iloc[-1]
        info["Air Temperature"] = f"{latest['AirTemp']:.1f} °C"
        info["Track Temperature"] = f"{latest['TrackTemp']:.1f} °C"
        info["Humidity"] = f"{latest['Humidity']:.1f} %"
        info["Pressure"] = f"{latest['Pressure']:.1f} hPa"
        info["Rain"] = "Yes" if latest.get("Rainfall", 0) > 0 else "No"
        if "WindSpeed" in latest:
            info["Wind Speed"] = f"{latest['WindSpeed']:.1f} m/s"
    else:
        info["Weather"] = "No weather data available for this session."

    return info

# format time by minutes:seconds.milliseconds
def fmt(td):
    if pd.isna(td):
        return "N/A"
    total_seconds = td.total_seconds()
    minutes = int(total_seconds // 60)
    seconds = total_seconds % 60
    return f"{minutes}:{seconds:06.3f}"  

#Lap information for each driver
def driver_lap_info(drivers_selected, lap_dict):
    """Return a nested dictionary with detailed lap info for each selected driver."""
    info = {}
    for driver in drivers_selected:
        lp = lap_dict[driver]
        driver_info = {
            "Driver": lp.Driver,
            "Team": lp.Team,
            "Lap Number": int(lp['LapNumber']),
            "Lap Time": fmt(lp.get('LapTime')),
            "Sector 1": fmt(lp.get('Sector1Time')),
            "Sector 2": fmt(lp.get('Sector2Time')),
            "Sector 3": fmt(lp.get('Sector3Time')),
            "Tyre Compound": lp.get("Compound", "Unknown"),
            "Tyre Life": lp.get("TyreLife", "N/A"),
            "Stint": int(lp.get('Stint', 0)),
            "Speed Across Finish Line": f"{lp.get('SpeedFL', 0):.1f} km/h" if pd.notna(lp.get('SpeedFL')) else "N/A",
            "Speed Trap": f"{lp.get('SpeedST', 0):.1f} km/h" if pd.notna(lp.get('SpeedST')) else "N/A",
            "End of Sector 1 (SpeedI1)": f"{lp.get('SpeedI1', 0):.1f} km/h" if pd.notna(lp.get('SpeedI1')) else "—",
            "End of Sector 2 (SpeedI2)": f"{lp.get('SpeedI2', 0):.1f} km/h" if pd.notna(lp.get('SpeedI2')) else "—",
            "Track Status": lp.get('TrackStatus', 'Clear'),
            "Is Personal Best": "Yes" if lp.get('IsPersonalBest', False) else "No",
            "Position": int(lp.get('Position', 0)) if pd.notna(lp.get('Position')) else "N/A",
            "Deleted?": "Yes" if lp.get('Deleted', False) else "No",
            "Fresh Tyre?": "Yes" if lp.get('FreshTyre', False) else "No",
            "Fuel Load": lp.get("FuelLoad", "N/A"),
            "ERS Deployed": lp.get("ERSDeployed", "N/A"),
            "ERS Harvested": lp.get("ERSHarvested", "N/A"),
            "DRS Usage": lp.get("DRS", "N/A"),
        }
        info[driver] = driver_info

    return info

def get_safety_car_laps(session: ff1.core.Session) -> list[int]:
    """
    A robust and reusable function to detect laps under Safety Car (SC) or Virtual Safety Car (VSC).
    
    This function identifies laps where the track status included SC ('4') or VSC ('6' or '7') at any point during the lap.
    It returns a sorted list of unique lap numbers that were affected by SC or VSC periods.
    
    The 'length' of safety car periods can be derived from the length of this list (total laps affected)
    or by grouping consecutive laps to find individual period lengths if needed.
    
    Parameters:
    - session: fastf1.core.Session - The loaded FastF1 session object (e.g., race session).
    
    Returns:
    - list[int]: Sorted list of lap numbers under SC or VSC.
    """
    # Ensure laps are loaded
    if session.laps.empty:
        session.load(laps=True, telemetry=False, weather=False, messages=False)
    
    laps = session.laps
    
    # TrackStatus is a string of unique status codes active during the lap
    # We look for '4' (SC), '6' (VSC deployed), '7' (VSC ending - still under VSC)
    mask = laps['TrackStatus'].str.contains('[467]', na=False)
    
    # Get unique lap numbers, convert to int, sort
    sc_laps = sorted(laps[mask]['LapNumber'].dropna().astype(int).unique().tolist())
    
    if not sc_laps:
        return []
    
    # Group into consecutive periods
    periods = []
    start = sc_laps[0]
    prev = sc_laps[0]
    for lap in sc_laps[1:]:
        if lap == prev + 1:
            prev = lap
        else:
            periods.append((start, prev))
            start = lap
            prev = lap
    periods.append((start, prev))
    
    return periods

# average pit lap time
def get_pit_lap_time(session, drivers):
    total_time = 0
    total_laps = 0
    for drv in drivers:
        laps = session.laps.pick_driver(drv)
        pit_laps = laps[laps['PitInTime'].notna()].copy()
        if pit_laps.empty:
            continue
        pit_laps["LapTimeSeconds"] = pit_laps["LapTime"].dt.total_seconds()
        valid_times = pit_laps["LapTimeSeconds"].dropna()
        if valid_times.empty:
            continue
        total_time += valid_times.sum()
        total_laps += len(valid_times)
    
    return total_time / total_laps if total_laps > 0 else None
    

# average first lap time
def get_first_lap_time(session, drivers):
    total_time = 0
    total_laps = 0
    for drv in drivers:
        laps = session.laps.pick_driver(drv)
        first_lap = laps[laps["LapNumber"] == 1].copy()
        if first_lap.empty:
            continue
        first_lap["LapTimeSeconds"] = first_lap["LapTime"].dt.total_seconds()
        valid_times = first_lap["LapTimeSeconds"].dropna()
        if valid_times.empty:
            continue
        total_time += valid_times.sum()
        total_laps += len(valid_times)
    
    return total_time / total_laps if total_laps > 0 else None

def driver_color_map(session, drivers_selected):
    """Assign unique line colors and dash styles per driver based on team color."""
    color_map = {}
    used_colors = {}

    for drv in drivers_selected:
        laps = session.laps.pick_drivers(drv)
        if laps.empty:
            continue

        # Get base team color (fallback to driver color, then grey)
        team_color = plotting.get_team_color(laps.iloc[0]['Team'], session=session)
        if not team_color:
            team_color = plotting.get_driver_color(drv, session=session) or '#808080'

        # Handle color variation if same team
        if team_color not in used_colors:
            used_colors[team_color] = 0
            final_color = team_color
            dash = 'solid'
        else:
            used_colors[team_color] += 1
            brightness = 0.7 if used_colors[team_color] == 1 else 1.4
            r, g, b = [int(team_color.lstrip('#')[i:i+2], 16) for i in (0, 2, 4)]
            r = max(0, min(255, int(r * brightness)))
            g = max(0, min(255, int(g * brightness)))
            b = max(0, min(255, int(b * brightness)))
            final_color = f"#{r:02x}{g:02x}{b:02x}"
            dash = 'dash' if used_colors[team_color] == 1 else 'dot'

        color_map[drv] = (final_color, dash)

    return color_map

def tire_map(session):
    """
    Returns a mapping of tire compounds available in the session.
    For sessions from 2019 onwards, it includes the specific true compound (e.g., 'HARD (C1)') where applicable.
    For older sessions, it uses the legacy compound names (e.g., 'SUPERSOFT', 'ULTRASOFT').
    Handles intermediates, wets, and unknowns uniformly.
    """
    laps = session.laps
    available_tires = {}
    compounds = laps['Compound'].unique()
    
    for compound in compounds:
        if compound in ['INTERMEDIATE', 'WET', 'UNKNOWN']:
            available_tires[compound] = compound
        else:
            if 'TrueCompound' in laps.columns:
                true_comp = laps[laps['Compound'] == compound]['TrueCompound'].dropna().unique()
                if len(true_comp) > 0:
                    available_tires[compound] = f"{compound} ({true_comp[0]})"
                else:
                    available_tires[compound] = compound
            else:
                available_tires[compound] = compound
    
    return available_tires

#average safety car lap time
def get_total_lap_time(session, drivers, sc_periods):  
    total_time = 0
    total_laps = 0
    for drv in drivers:
        for start_lap, end_lap in sc_periods:
            laps = session.laps.pick_driver(drv)
            laps = laps[(laps["LapNumber"] >= start_lap) & (laps["LapNumber"] <= end_lap)].copy()
            if laps.empty:
                continue
            laps["LapTimeSeconds"] = laps["LapTime"].dt.total_seconds()
            valid_times = laps["LapTimeSeconds"].dropna()
            if valid_times.empty:
                continue
            total_time += valid_times.sum()
            total_laps += len(valid_times)
    
    return total_time / total_laps if total_laps > 0 else None