"""Phone-sized charts for sharing Paper 1 results on WhatsApp.

Numbers are copied from ../README.md (integrated annual results, medians over
300 simulated paths) and the original draft's Table VIII. All results are
simulated with illustrative inputs. Run: python make_charts.py
"""
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = pathlib.Path(__file__).parent
BLUE, ORANGE, GREY = "#257de0", "#f47230", "#9a9a9a"
INK, INK2 = "#191919", "#666666"
plt.rcParams.update({"font.size": 15, "axes.edgecolor": "#cccccc", "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK, "text.color": INK})


def frame(title, subtitle, footer="Simulated, illustrative inputs · Coimbatore campus, 200 kWp solar"):
    fig, ax = plt.subplots(figsize=(7.2, 9), dpi=150)   # 1080 x 1350 px
    fig.subplots_adjust(left=0.36, right=0.93, top=0.80, bottom=0.12)
    fig.text(0.05, 0.94, title, fontsize=21, weight="bold", va="top")
    fig.text(0.05, 0.875, subtitle, fontsize=13.5, color=INK2, va="top", linespacing=1.4)
    fig.text(0.05, 0.03, footer, fontsize=11, color=INK2)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color="#eeeeee")
    ax.set_axisbelow(True)
    return fig, ax


def hbars(ax, labels, values, colors, fmt):
    y = range(len(labels))[::-1]
    ax.barh(list(y), values, color=colors, height=0.58)
    span = max(abs(v) for v in values)
    for yi, v in zip(y, values):
        ax.text(v + (0.02 * span if v >= 0 else -0.02 * span), yi, fmt(v),
                va="center", ha="left" if v >= 0 else "right", fontsize=14, weight="bold",
                bbox=dict(facecolor="white", edgecolor="none", pad=1.5), zorder=3)
    ax.set_yticks(list(y), labels)


# 1. The draft's sunny-day trap
fig, ax = frame("1. The draft assumed every day is sunny",
                "Spare campus solar vs what 25 bikes need (29 kWh/day).\nFrom the draft's own Table VIII.",
                footer="Source: original draft, illustrative clear-day model · 200 kWp campus solar")
hbars(ax, ["Clear day\n(100% solar)", "Slightly cloudy\n(85% solar)", "Cloudy\n(80% solar)"],
      [118, 16.8, 0.2], BLUE, lambda v: f"{v:g} kWh")
ax.axvline(29.17, color=ORANGE, lw=2.5, ls="--")
ax.text(32, -0.55, "← bikes need 29 kWh", color=ORANGE, fontsize=13, weight="bold", va="center")
ax.set_ylim(-0.85, 2.45)
ax.set_xlabel("Spare solar per day (kWh)")
ax.set_xlim(-4, 140)
fig.savefig(OUT / "1_sunny_day_trap.png")

# 2. Which campus design makes money
L = 1e5
fig, ax = frame("2. Students make it pay",
                "15-year value of each design (₹ lakh, discounted).\nBlue = gain, orange = loss.")
labels = ["25 sockets,\nemployees only", "15 sockets,\nemployees only",
          "Shared, 10 student\nvisits/day", "Shared, 22 student\nvisits/day", "Shared, 25 student\nvisits/day"]
vals = [-245417 / L, -182180 / L, 68903 / L, 186628 / L, 207387 / L]
hbars(ax, labels, vals, [ORANGE if v < 0 else BLUE for v in vals],
      lambda v: f"{'+' if v > 0 else '−'}₹{abs(v):.2f} L")
ax.axvline(0, color=INK2, lw=1)
ax.set_xlim(-4.4, 3.2)
ax.set_xlabel("15-year net value (₹ lakh)")
fig.savefig(OUT / "2_designs_value.png")

# 3. Pricing algorithms
fig, ax = frame("3. Best way to price students",
                "Share of 300 futures where the money is back\nby year 7 (22 student visits/day, employees fully served).")
hbars(ax, ["Fixed ₹13", "Negative-order\npricing", "Learning algorithm\n(bandit)", "Mathematical\nlookup table"],
      [129 / 3, 155 / 3, 207 / 3, 212 / 3], BLUE, lambda v: f"{v:.0f}%")
ax.set_xlim(0, 100)
ax.set_xlabel("Futures recovered by year 7 (%)")
fig.savefig(OUT / "3_pricing_algorithms.png")

# 4. What breaks the 7 years
fig, ax = frame("4. What breaks the 7 years",
                "15-year value of the best design when one thing\ngoes wrong (₹ lakh). Payback year in brackets.")
labels = ["Best design\n(payback yr 7)", "Weekend demand\nhalved (yr 10)",
          "Students very\nprice-sensitive (never)", "Closed on\nweekends (never)"]
vals = [186628 / L, 83218 / L, -32892 / L, -35154 / L]
hbars(ax, labels, vals, [ORANGE if v < 0 else BLUE for v in vals],
      lambda v: f"{'+' if v > 0 else '−'}₹{abs(v):.2f} L")
ax.axvline(0, color=INK2, lw=1)
ax.set_xlim(-1.4, 2.4)
ax.set_xlabel("15-year net value (₹ lakh)")
fig.savefig(OUT / "4_risks.png")
print("charts written to", OUT)
