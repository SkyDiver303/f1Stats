from fastf1 import plotting
plotting.setup_mpl()

def plot_telemetry_comparison(session, lap1, lap2, title="Telemetry Comparison"):
    tel1 = lap1.get_telemetry().add_distance()
    tel2 = lap2.get_telemetry().add_distance()

    # Official FastF1 color helpers
    color1 = plotting.team_color(lap1['Team'])
    color2 = plotting.team_color(lap2['Team'])

    fig, ax = plt.subplots(4, 1, figsize=(14, 12), sharex=True)

    # Speed
    ax[0].plot(tel1['Distance'], tel1['Speed'], color=color1, label=lap1['Driver'], linewidth=2)
    ax[0].plot(tel2['Distance'], tel2['Speed'], color=color2, label=lap2['Driver'], linewidth=2)
    ax[0].set_ylabel("Speed (km/h)")
    ax[0].legend()

    # Throttle
    ax[1].plot(tel1['Distance'], tel1['Throttle'], color=color1, linewidth=2)
    ax[1].plot(tel2['Distance'], tel2['Throttle'], color=color2, linewidth=2)
    ax[1].set_ylabel("Throttle (%)")

    # Brake
    ax[2].plot(tel1['Distance'], tel1['Brake'], color=color1, linewidth=2)
    ax[2].plot(tel2['Distance'], tel2['Brake'], color=color2, linewidth=2)
    ax[2].set_ylabel("Brake")

    # Gear
    ax[3].plot(tel1['Distance'], tel1['nGear'], color=color1, linewidth=2)
    ax[3].plot(tel2['Distance'], tel2['nGear'], color=color2, linewidth=2)
    ax[3].set_ylabel("Gear")
    ax[3].set_xlabel("Distance (m)")

    plt.suptitle(title)
    plt.tight_layout()
    return fig
