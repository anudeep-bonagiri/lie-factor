import matplotlib.pyplot as plt
import pandas as pd

# Load the dataset
df = pd.read_csv("data.csv")

# Set up the figure styling
plt.figure(figsize=(10, 6), dpi=300)
plt.rcParams["font.sans-serif"] = "DejaVu Sans"
plt.rcParams["axes.edgecolor"] = "#cccccc"
plt.rcParams["axes.linewidth"] = 0.8

# Plot the life expectancy series
plt.plot(
    df["year"],
    df["life_expectancy_0"],
    color="#1f77b4",
    linewidth=2.2,
    label="Life Expectancy",
)

# Title and labels
plt.title(
    "Life Expectancy at Birth — United States (1880–2023)",
    fontsize=14,
    fontweight="bold",
    pad=16,
)
plt.xlabel("Year", fontsize=11, labelpad=10)
plt.ylabel("Life Expectancy (Years)", fontsize=11, labelpad=10)

# Formatting axes and grid
plt.grid(True, linestyle="--", alpha=0.5, color="#d3d3d3")
plt.xlim(df["year"].min(), df["year"].max())
plt.ylim(30, 85)

# Annotate the most recent data point
latest_row = df.loc[df["year"].idxmax()]
plt.scatter(
    latest_row["year"], latest_row["life_expectancy_0"], color="#1f77b4", s=30
)
plt.annotate(
    f"{latest_row['life_expectancy_0']:.1f} yrs ({int(latest_row['year'])})",
    xy=(latest_row["year"], latest_row["life_expectancy_0"]),
    xytext=(-70, 10),
    textcoords="offset points",
    fontsize=9,
    fontweight="semibold",
    color="#1f77b4",
    arrowprops=dict(arrowstyle="->", color="#1f77b4", lw=0.8),
)

# Clean borders
plt.gca().spines["top"].set_visible(False)
plt.gca().spines["right"].set_visible(False)

# Adjust layout and save
plt.tight_layout()
plt.savefig("chart.png", dpi=300)
plt.close()
