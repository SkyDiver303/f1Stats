import matplotlib.pyplot as plt
from fastf1 import plotting
import pandas as pd

plotting.setup_mpl(mpl_timedelta_support=True, color_scheme='fastf1')

def plot_telemetry_comparison(session, lap_dict, title):
    if not lap_dict:
        raise ValueError("No laps provided")

    tel = {drv: lp.get_telemetry().add_distance() for drv, lp in lap_dict.items()}

    color = {}
    for drv, lp in lap_dict.items():
        team_color = plotting.get_team_color(lp.Team, session=session)
        color[drv] = team_color or plotting.get_driver_color(lp.Driver, session=session) or '#808080'

    fig, ax = plt.subplots(4, 1, figsize=(16, 10), sharex=True)

    for drv, lp in lap_dict.items():
        label = f"{lp.Driver} ({lp.Team})"
        ax[0].plot(tel[drv]['Distance'], tel[drv]['Speed'], color=color[drv], label=label, linewidth=2.5)
        ax[1].plot(tel[drv]['Distance'], tel[drv]['Throttle'] * 100, color=color[drv], linewidth=2)
        ax[2].plot(tel[drv]['Distance'], tel[drv]['Brake'] * 100, color=color[drv], linewidth=2)
        ax[3].plot(tel[drv]['Distance'], tel[drv]['nGear'], color=color[drv], linewidth=2, drawstyle='steps-post')

    ax[0].set_ylabel("Speed (km/h)")
    ax[1].set_ylabel("Throttle (%)")
    ax[2].set_ylabel("Brake (%)")
    ax[3].set_ylabel("Gear")
    ax[3].set_xlabel("Distance (m)")

    for a in ax:
        a.legend()
        a.grid(True, alpha=0.3)

    ax[1].set_ylim(0, 105)
    ax[2].set_ylim(0, 105)

    plt.suptitle(title, fontsize=16, fontweight='bold')
    plt.tight_layout()
    return fig
