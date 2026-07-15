"""Central configuration: paths, constants, and plot styling.

Keeping these in one place means every notebook imports the same
definitions — no magic numbers scattered across the project.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import seaborn as sns

# ---------------------------------------------------------------- paths ---
PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
FIGURES_DIR = PROJECT_ROOT / "reports" / "figures"

# ------------------------------------------------------ domain constants ---
# DOT standard: a flight is "delayed" if it arrives 15+ minutes late.
OTP_THRESHOLD_MIN = 15

# Official DOT delay-cause columns in flights.csv and readable labels.
DELAY_CAUSE_COLS = {
    "AIRLINE_DELAY": "Carrier",
    "LATE_AIRCRAFT_DELAY": "Late Aircraft",
    "AIR_SYSTEM_DELAY": "NAS (Air System)",
    "WEATHER_DELAY": "Weather",
    "SECURITY_DELAY": "Security",
}

# Causes the airline can directly act on (vs. external factors).
CONTROLLABLE_CAUSES = ["AIRLINE_DELAY", "LATE_AIRCRAFT_DELAY"]

# The 14 DOT reporting carriers of 2015 (BTS lookup service is unreliable,
# and this set is small and historically fixed, so we pin it here).
CARRIER_NAMES = {
    "AA": "American Airlines",
    "AS": "Alaska Airlines",
    "B6": "JetBlue Airways",
    "DL": "Delta Air Lines",
    "EV": "ExpressJet Airlines",
    "F9": "Frontier Airlines",
    "HA": "Hawaiian Airlines",
    "MQ": "Envoy Air (American Eagle)",
    "NK": "Spirit Airlines",
    "OO": "SkyWest Airlines",
    "UA": "United Airlines",
    "US": "US Airways",
    "VX": "Virgin America",
    "WN": "Southwest Airlines",
}

CANCELLATION_REASONS = {
    "A": "Airline/Carrier",
    "B": "Weather",
    "C": "National Air System",
    "D": "Security",
}

# Industry estimate used as a cost proxy (FAA/Airlines for America figure,
# direct aircraft operating cost per minute of delay — cite in the README).
COST_PER_DELAY_MINUTE_USD = 74.0


# ------------------------------------------------------------- plotting ---
def set_plot_style() -> None:
    """Apply one consistent chart style across every notebook."""
    sns.set_theme(style="whitegrid", context="notebook")
    plt.rcParams.update(
        {
            "figure.figsize": (11, 5.5),
            "figure.dpi": 110,
            "axes.titlesize": 13,
            "axes.titleweight": "bold",
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )


def save_fig(fig, name: str) -> Path:
    """Save a figure to reports/figures with standard settings."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    path = FIGURES_DIR / f"{name}.png"
    fig.savefig(path, bbox_inches="tight", dpi=150)
    return path
