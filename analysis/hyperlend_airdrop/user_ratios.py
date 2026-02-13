import matplotlib.pyplot as plt
import polars as pl
import seaborn as sns
from loguru import logger

from hyperlend_config import DECIMAL_PRECISION

ratio_df = (
    pl.scan_csv(
        "export/hyperlend_points.csv",
        schema={
            "wallet_address": pl.String,
            "points": pl.Decimal(None, DECIMAL_PRECISION),
            "hwhype_invariant": pl.Decimal(None, DECIMAL_PRECISION),
        },
    )
    .collect()
    .with_columns(
        (pl.col("points") / pl.col("hwhype_invariant"))
        .cast(pl.Decimal(None, DECIMAL_PRECISION))
        .alias("overall_ratio")
    )
    .filter(pl.col("points") > 0)
)
logger.info(ratio_df)

sns.set_theme(style="darkgrid", font="monospace")

# Create subplots
fig, axes = plt.subplots(2, 2, figsize=(12, 12))

# 1. Violin plot
sns.violinplot(
    y=ratio_df["overall_ratio"].to_numpy(), ax=axes[0, 0], color=sns.color_palette()[0]
)
axes[0, 0].set_title("Violin Plot: Ratio Distribution", fontweight="bold")
axes[0, 0].set_ylabel("Points / Invariant Ratio")

# 2. Box plot with strip overlay
sns.boxplot(
    y=ratio_df["overall_ratio"].to_numpy(), ax=axes[0, 1], color=sns.color_palette()[1]
)
# sns.stripplot(y=ratio_df['overall_ratio'].to_numpy(), ax=axes[0, 1], color='black', size=8, alpha=0.6)
axes[0, 1].set_title("Box Plot + Strip: Ratio Distribution", fontweight="bold")
axes[0, 1].set_ylabel("Points / Invariant Ratio")

# 3. KDE plot
sns.kdeplot(
    data=ratio_df["overall_ratio"].to_numpy(),
    ax=axes[1, 0],
    fill=True,
    color=sns.color_palette()[2],
)
axes[1, 0].set_title("KDE: Ratio Density", fontweight="bold")
axes[1, 0].set_xlabel("Points / Invariant Ratio")
axes[1, 0].set_ylabel("Density")

# 4. ECDF plot
sns.ecdfplot(
    data=ratio_df["overall_ratio"].to_numpy(),
    ax=axes[1, 1],
    color=sns.color_palette()[3],
)
axes[1, 1].set_title("ECDF: Cumulative Distribution", fontweight="bold")
axes[1, 1].set_xlabel("Points / Invariant Ratio")
axes[1, 1].set_ylabel("Proportion")

plt.suptitle("Ratio Distribution", fontweight="bold", fontsize=16)
# plt.suptitle("Zero Points ignored", fontsize=12)
plt.tight_layout()
plt.savefig(
    "analysis/hyperlend_airdrop/viz/ratio_distribution.png",
    dpi=300,
    bbox_inches="tight",
)
# plt.show()
