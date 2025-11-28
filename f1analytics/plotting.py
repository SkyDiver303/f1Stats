from fastf1 import plotting
import matplotlib.pyplot as plt

plotting.setup_mpl()

def plot_telemetry_comparison(session, lap1, lap2, title="Fastest Lap Comparison"):
    tel1 = lap1.get_telemetry().add_distance()
    tel2 = lap2.get_telemetry().add_distance()
    
    fig, ax = plt.subplots(4, 1, figsize=(14, 12), sharex=True)
    
    # Hardcoded team colors (fastf1 official hex) — avoids the buggy get_driver_color
    # You can add more drivers/teams here as needed
    driver_colors = {
        'VER': '#1E5BC6',  # Red Bull
        'PER': '#1E5BC6',  # Red Bull
        'NOR': '#FF6600',  # McLaren (papaya)
        'PIA': '#FF6600',  # McLaren
        'LEC': '#DC0000',  # Ferrari
        'SAI': '#DC0000',  # Ferrari
        'HAM': '#00D2BE',  # Mercedes
        'RUS': '#00D2BE',  # Mercedes
        'ALO': '#009E49',  # Aston Martin
        'STR': '#009E49',  # Aston Martin
        # Add more as you test (e.g., 'TSU': '#4463C0' for RB)
    }
    
    color1 = driver_colors.get(lap1['Driver'], '#808080')  # Gray fallback
    color2 = driver_colors.get(lap2['Driver'], '#808080')  # Gray fallback

    # Speed
    ax[0].plot(tel1['Distance'], tel1['Speed'], color=color1, label=lap1['Driver'], linewidth=2)
    ax[0].plot(tel2['Distance'], tel2['Speed'], color=color2, label=lap2['Driver'], linewidth=2)
    ax[0].set_ylabel("Speed (km/h)")
    ax[0].legend()

    # Throttle
    ax[1].plot(tel1['Distance'], tel1['Throttle'], color=color1, alpha=0.8, linewidth=2)
    ax[1].plot(tel2['Distance'], tel2['Throttle'], color=color2, alpha=0.8, linewidth=2)
    ax[1].set_ylabel("Throttle (%)")

    # Brake
    ax[2].plot(tel1['Distance'], tel1['Brake'], color=color1, alpha=0.8, linewidth=2)
    ax[2].plot(tel2['Distance'], tel2['Brake'], color=color2, alpha=0.8, linewidth=2)
    ax[2].set_ylabel("Brake")

    # Gear
    ax[3].plot(tel1['Distance'], tel1['nGear'], color=color1, alpha=0.8, linewidth=2)
    ax[3].plot(tel2['Distance'], tel2['nGear'], color=color2, alpha=0.8, linewidth=2)
    ax[3].set_ylabel("Gear")
    ax[3].set_xlabel("Distance (m)")

    plt.suptitle(title)
    plt.tight_layout()
    return fig