"""Persian (Farsi) rendering utilities for matplotlib figures and shared paths."""

import os
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import arabic_reshaper
from bidi.algorithm import get_display

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # package root
DATA = os.path.join(BASE, "data")
FIGS = os.path.join(BASE, "figures")
RESULTS = os.path.join(BASE, "results")
FONT_REG = os.path.join(BASE, "fonts", "Vazirmatn-Regular.ttf")
FONT_BOLD = os.path.join(BASE, "fonts", "Vazirmatn-Bold.ttf")

for d in (FIGS, RESULTS):
    os.makedirs(d, exist_ok=True)

for f in (FONT_REG, FONT_BOLD):
    if os.path.exists(f):
        font_manager.fontManager.addfont(f)
plt.rcParams["font.family"] = "Vazirmatn"
plt.rcParams["axes.unicode_minus"] = False


def fa(text: str) -> str:
    """Shape + reorder Persian text so matplotlib renders it correctly (RTL)."""
    return get_display(arabic_reshaper.reshape(text))


def savefig(fig, name: str, dpi: int = 150):
    path = os.path.join(FIGS, name)
    fig.savefig(path, dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    print(f"[fig] {path}")
    return path
