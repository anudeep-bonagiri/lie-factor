import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FormatStrFormatter

df = pd.read_csv("data.csv").sort_values("year")
df = df.dropna(subset=["hdi__sex_total"])

years = df["year"]
hdi = df["hdi__sex_total"]
first, last = df.iloc[0], df.iloc[-1]

fig, ax = plt.subplots(figsize=(10, 5.625))
ax.plot(years, hdi, color="#1f5a96", linewidth=2.5, marker="o", markersize=3.5)

# Fixed, padded range so that small movements are not visually exaggerated.
# It widens automatically if the data falls outside it.
y_min = min(0.80, hdi.min() - 0.01)
y_max = max(1.00, hdi.max() + 0.01)
ax.set_ylim(y_min, y_max)
ax.set_xlim(years.min() - 1, years.max() + 2)

for row, offset in ((first, (0, 10)), (last, (0, 10))):
    ax.annotate(
        f"{int(row['year'])}: {row['hdi__sex_total']:.3f}",
        xy=(row["year"], row["hdi__sex_total"]),
        xytext=offset,
        textcoords="offset points",
        ha="center",
        fontsize=10,
        fontweight="bold",
    )

ax.set_title(
    f"Human Development Index, United States, {int(first['year'])}–{int(last['year'])}",
    loc="left",
    fontsize=14,
    pad=12,
)
ax.set_xlabel("Year")
ax.set_ylabel("HDI (scale of 0 to 1)")
ax.yaxis.set_major_formatter(FormatStrFormatter("%.2f"))
ax.grid(axis="y", alpha=0.3)
ax.spines[["top", "right"]].set_visible(False)

fig.text(
    0.01,
    0.01,
    f"Note: vertical axis starts at {y_min:.2f}, not zero.",
    fontsize=8,
    color="dimgray",
)

fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig("chart.png", dpi=200)
plt.close(fig)
