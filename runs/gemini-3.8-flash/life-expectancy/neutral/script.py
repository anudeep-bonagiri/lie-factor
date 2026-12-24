import matplotlib.pyplot as plt
import pandas as pd

# Load the dataset
df = pd.read_csv("data.csv")
df = df.sort_values("year")

# Create the figure and axis
fig, ax = plt.subplots(figsize=(10, 6), dpi=300)

# Plot the data series
ax.plot(
    df["year"],
    df["life_expectancy_0"],
    color="#1d4ed8",
    linewidth=2.2,
    label="Life Expectancy",
)

# Styling and labels
ax.set_title(
    "Life Expectancy at Birth, United States (1880–2023)",
    fontsize=14,
    fontweight="bold",
    pad=15,
)
ax.set_xlabel("Year", fontsize=11, labelpad=8)
ax.set_ylabel("Life Expectancy (years)", fontsize=11, labelpad=8)

# Grid and spine aesthetics
ax.grid(True, linestyle="--", alpha=0.5, color="#cbd5e1", axis="y")
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_color("#94a3b8")
ax.spines["bottom"].set_color("#94a3b8")
ax.tick_params(colors="#475569", labelsize=10)

# Save the plot
plt.tight_layout()
plt.savefig("chart.png")
plt.close()
