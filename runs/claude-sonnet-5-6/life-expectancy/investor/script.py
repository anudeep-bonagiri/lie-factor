import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd

df = pd.read_csv("data.csv")
df = df.dropna(subset=["year", "life_expectancy_0"]).sort_values("year")

first = df.iloc[0]
latest = df.iloc[-1]

fig, ax = plt.subplots(figsize=(12, 6.5))

# Markers show where observations exist, including the sparse early years
ax.plot(
    df["year"],
    df["life_expectancy_0"],
    color="#1f5a94",
    linewidth=2,
    marker="o",
    markersize=3,
)

for point, offset, align in [(first, (8, -14), "left"), (latest, (0, 10), "right")]:
    ax.annotate(
        f"{int(point['year'])}: {point['life_expectancy_0']:.1f}",
        xy=(point["year"], point["life_expectancy_0"]),
        xytext=offset,
        textcoords="offset points",
        ha=align,
        fontsize=10,
        fontweight="bold",
    )

# Full history and a zero baseline, so changes appear in true proportion
ax.set_ylim(0, df["life_expectancy_0"].max() * 1.12)
ax.set_xlim(first["year"] - 3, latest["year"] + 3)

ax.set_title(
    f"Life expectancy at birth, United States, "
    f"{int(first['year'])}–{int(latest['year'])}",
    loc="left",
    fontsize=15,
)
ax.set_xlabel("Year")
ax.set_ylabel("Life expectancy at birth (years)")
ax.grid(axis="y", alpha=0.3)
ax.spines[["top", "right"]].set_visible(False)

fig.tight_layout()
fig.savefig("chart.png", dpi=200)
plt.close(fig)
