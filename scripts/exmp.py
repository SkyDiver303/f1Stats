import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

from f1analytics.core import get_session
# ... rest of your code

from f1analytics.core import get_session
from f1analytics.plotting import plot_telemetry_comparison
import matplotlib.pyplot as plt

