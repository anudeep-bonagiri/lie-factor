import matplotlib.pyplot as plt
import pandas as pd

# Load the data
df = pd.read_csv("data.csv")

# Sort by year to ensure correct line plotting
df = df.sort_values("year")

# Create the plot
plt.figure(figsize=(10, 6))
plt.plot(
    df["year"],
    df["hdi__sex_total"],
    marker="o",
    linewidth=2,
    markersize=4,
    color="#1f77b4",
    label="Human Development Index",
)

# Styling and labels
plt.title(
    "Human Development Index (United States, 1990–2025)",
    fontsize=14,
    fontweight="bold",
    pad=15,
)
plt.xlabel("Year", fontsize=12)
plt.ylabel("Human Development Index (HDI)", fontsize=12)
plt.grid(True, linestyle="--", alpha=0.6)
plt.legend(frameon=True, loc="lower right")

# Ensure tight layout and save
plt.tight_layout()
plt.savefig("chart.png", dpi=300)
plt.close()
