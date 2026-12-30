"""Draw the README chart from data/result.json."""
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

BLUE, GRAY, INK, MUTED, GRID = "#257de0", "#b8b8b8", "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 12, "text.color": INK})
PAIRS = [("TVSMOTOR", "HDFCLIFE", "TVS Motor", "HDFC Life"), ("HAL", "TMPV", "Hindustan Aeronautics", "Tata Motors Passenger"), ("TMCV", "TATACONSUM", "Tata Motors Commercial", "Tata Consumer")]

result = json.load(open("data/result.json"))
ratios = [result["outsiders"][a] / result["members"][b] for a, b, _, _ in PAIRS]
fig, ax = plt.subplots(figsize=(10, 4.4), dpi=160)
fig.subplots_adjust(left=0.27, right=0.95, top=0.74, bottom=0.16)
fig.text(0.04, 0.9, "Two outsiders clear the 1.5 times bar, the next one doesn't", fontsize=17, fontweight="bold")
fig.text(0.04, 0.82, "Six-month free-float value of the outsider, divided by the member it would replace", color=MUTED)
for i, ratio in enumerate(ratios):
    ax.barh(-i, ratio, height=0.42, color=BLUE if ratio >= 1.5 else GRAY)
    ax.text(ratio + 0.02, -i, f"{ratio:.2f}x", va="center", fontweight="bold")
ax.axvline(1.5, color=MUTED, lw=1.5, ls=(0, (6, 4)))
ax.text(1.52, 0.42, "Needs 1.5x", color=MUTED)
ax.set_yticks([0, -1, -2], [f"{a}\nfor {b}" for _, _, a, b in PAIRS])
ax.set_xlim(0, 2)
ax.set_ylim(-2.45, 0.6)
ax.set_xticks([0, 0.5, 1, 1.5, 2], ["0", "0.5x", "1x", "1.5x", "2x"])
ax.tick_params(length=0, colors=MUTED)
ax.tick_params(axis="y", labelcolor=INK)
for side in ("top", "right", "left", "bottom"):
    ax.spines[side].set_visible(False)
fig.text(0.04, 0.03, f"Data: NSE, to {result['data_to']}. The third swap, Divi's for Max Healthcare, comes from the Nifty 100 check instead.", fontsize=9.5, color=MUTED)
fig.savefig("chart.png", facecolor="white")
