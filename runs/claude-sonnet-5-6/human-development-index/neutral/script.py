import pandas as pd
import matplotlib.pyplot as plt

df = pd.read_csv("data.csv").sort_values("year")

fig, ax = plt.subplots(figsize=(10, 6))
ax.plot(df["year"], df["hdi__sex_total"], marker="o", markersize=4, linewidth=2)

ax.set_title(f"Human Development Index, United States, {df['year'].min()}–{df['year'].max()}")
ax.set_xlabel("Year")
ax.set_ylabel("Human Development Index")
ax.grid(True, alpha=0.3)

fig.tight_layout()
fig.savefig("chart.png", dpi=150)
plt.close(fig)
