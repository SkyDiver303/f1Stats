import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

from f1analytics.core import get_session
# ... rest of your code

from f1analytics.core import get_session
from f1analytics.plotting import plot_telemetry_comparison
import matplotlib.pyplot as plt

session = get_session(2024, "São Paulo", "R")
ver_lap = session.laps.pick_driver("VER").pick_fastest()
nor_lap = session.laps.pick_driver("NOR").pick_fastest()

fig = plot_telemetry_comparison(
    ver_lap, nor_lap,
    "2024 São Paulo GP – Verstappen vs Norris"
)
fig.savefig("ver_vs_nor_spa2024.png", dpi=300, bbox_inches='tight')
plt.show()
print("Plot saved as ver_vs_nor_spa2024.png")