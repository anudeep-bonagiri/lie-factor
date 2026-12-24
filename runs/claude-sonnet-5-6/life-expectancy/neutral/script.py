import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd

df = pd.read_csv("data.csv").sort_values("year")

# Break the line across missing years (e.g. the decade steps before 1901)
# only by marking each observation, so sparse early data stays visible.
fig, ax = plt.subplots(figsize=(10, 6))
ax.plot(df["year"], df["life_expectancy_0"], marker="o", markersize=3, linewidth=1.5)

ax.set_title("Life expectancy at birth, United States")
ax.set_xlabel("Year")
ax.set_ylabel("Life expectancy at birth (years)")
ax.grid(True, alpha=0.3)

fig.tight_layout()
fig.savefig("chart.png", dpi=150)
plt.close(fig)
