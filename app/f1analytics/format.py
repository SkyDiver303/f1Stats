import matplotlib.pyplot as plt
from fastf1 import plotting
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



