# f1analytics/plotting.py
import matplotlib.pyplot as plt
from fastf1 import plotting

plotting.setup_mpl(mpl_timedelta_support=True, color_scheme='fastf1')

def plot_telemetry_comparison(session, lap1, lap2, title="Telemetry Comparison"):
    """
    Safely plot two laps with proper team/driver colors.
    Works reliably even in tricky sessions.
    """
    # --- Safety first ---
    if lap1 is None or lap2 is None:
        raise ValueError("One or both laps are None")
    
    # Get telemetry safely
    tel1 = lap1.get_telemetry().add_distance()
    tel2 = lap2.get_telemetry().add_distance()

    # --- Correct way to get colors (2024+) ---
    # Use the functions from fastf1.plotting, not session.team_color!
    color1 = plotting.get_team_color(lap1['Team'], session=session)
    color2 = plotting.get_team_color(lap2['Team'], session=session)

    # Fallback if team color missing (very rare)
    if not color1:
        color1 = plotting.get_driver_color(lap1['Driver'], session=session) or '#808080'
    if not color2:
        color2 = plotting.get_driver_color(lap2['Driver'], session=session) or '#808080'

    fig, ax = plt.subplots(4, 1, figsize=(15, 10), sharex=True)

    # Speed
    ax[0].plot(tel1['Distance'], tel1['Speed'], color=color1, label=f"{lap1['Driver']} ({lap1['Team']})", linewidth=2.5)
    ax[0].plot(tel2['Distance'], tel2['Speed'], color=color2, label=f"{lap2['Driver']} ({lap2['Team']})", linewidth=2.5)
    ax[0].set_ylabel("Speed (km/h)")
    ax[0].legend()
    ax[0].grid(True, alpha=0.3)

    # Throttle
    ax[1].plot(tel1['Distance'], tel1['Throttle'] * 100, color=color1, linewidth=2)
    ax[1].plot(tel2['Distance'], tel2['Throttle'] * 100, color=color2, linewidth=2)
    ax[1].set_ylabel("Throttle (%)")
    ax[1].set_ylim(0, 105)
    ax[1].grid(True, alpha=0.3)

    # Brake
    ax[2].plot(tel1['Distance'], tel1['Brake'] * 100, color=color1, linewidth=2)
    ax[2].plot(tel2['Distance'], tel2['Brake'] * 100, color=color2, linewidth=2)
    ax[2].set_ylabel("Brake (%)")
    ax[2].set_ylim(0, 105)
    ax[2].grid(True, alpha=0.3)

    # Gear
    ax[3].plot(tel1['Distance'], tel1['nGear'], color=color1, linewidth=2, drawstyle='steps-post')
    ax[3].plot(tel2['Distance'], tel2['nGear'], color=color2, linewidth=2, drawstyle='steps-post')
    ax[3].set_ylabel("Gear")
    ax[3].set_xlabel("Distance (m)")
    ax[3].grid(True, alpha=0.3)

    plt.suptitle(title, fontsize=16, fontweight='bold')
    plt.tight_layout()
    return fig