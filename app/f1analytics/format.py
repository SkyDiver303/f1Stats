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
    
    Example usage:
    import fastf1 as ff1
    session = ff1.get_session(2023, 'Monza', 'R')
    session.load()
    sc_laps = get_safety_car_laps(session)
    print(sc_laps)
    print(f"Total laps under SC/VSC: {len(sc_laps)}")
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

