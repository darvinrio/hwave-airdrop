from utils.millify import fmt_number
import polars as pl
import seaborn as sns
import matplotlib.pyplot as plt
import numpy as np
from loguru import logger

WALLET_ADDRESS = "0x30F8b1ECA85868A9b6a31AEA518Dd748b2F6C5A9"
# WALLET_ADDRESS = "0x250B6caA76Cf8C72B8ecD546D78dC096fa8eB824"
# WALLET_ADDRESS = "0x2a87500c79121991Fd162258A4532538D7f6f29b"


# Load and prepare data
hist_df = pl.scan_csv("output/hyperlend/6_distribution_historical.csv").filter(
    pl.col("wallet_address") == WALLET_ADDRESS
)
point_df = pl.scan_csv("output/hyperlend/5_ratio.csv")

# aggregate per wallet-epoch
wallet_epoch = hist_df.group_by(["wallet_address", "epoch", "ratio"]).agg(
    [
        pl.col("hwhype_invariant").sum().alias("epoch_invariant"),
        pl.col("points").sum().alias("epoch_points"),
    ]
)

# aggregate per wallet
wallet_total = wallet_epoch.group_by(["wallet_address"]).agg(
    [
        pl.col("epoch_invariant").sum().alias("total_invariant"),
        pl.col("epoch_points").sum().alias("total_points"),
    ]
)

# calculate epoch weightage
wallet_epoch_weights = (
    wallet_epoch.join(
        wallet_total,
        on="wallet_address",
        how="left",
    )
    .with_columns(
        [
            (pl.col("epoch_invariant") / pl.col("total_invariant")).alias(
                "epoch_invariant_weight"
            ),
            (pl.col("epoch_points") / pl.col("total_points")).alias(
                "epoch_points_weight"
            ),
        ]
    )
    .select(
        [
            "wallet_address",
            "epoch",
            "ratio",
            "epoch_invariant",
            "epoch_points",
            "epoch_invariant_weight",
            "epoch_points_weight",
        ]
    )
)

full_df = point_df.join(wallet_epoch_weights, on="epoch", how="left")

# logger.debug(f"full_df: \n {full_df.collect()}")
# logger.debug(f"full_df cols: {full_df.collect_schema().names()}")


sns.set_theme(style="dark", font="monospace")
fig, ax1 = plt.subplots(figsize=(12, 6))

x = full_df.select("epoch").collect().to_series().to_numpy()
width = 0.35

# left axis
bars1 = ax1.bar(
    x=x - width / 2,
    height=full_df.select("epoch_invariant").collect().to_series().to_numpy(),
    width=width,
    label="User Invariant Points",
    color=sns.color_palette()[0],
    alpha=0.8,
)

ax2 = ax1.twinx()
bars2 = ax2.bar(
    x=x + width / 2,
    height=full_df.select("totalPoints").collect().to_series().to_numpy(),
    width=width,
    label="Vault Points",
    color=sns.color_palette()[1],
    alpha=0.8,
)

# right axis
ax3 = ax1.twinx()
ax3.spines["right"].set_position(("outward", 60))
line = ax3.plot(
    x,
    full_df.select("ratio").collect().to_series().to_numpy(),
    label="Epoch Ratio",
    color=sns.color_palette()[3],
    linewidth=2.5,
    marker="o",
    markersize=6,
)

# labels
ax1.set_xlabel("Epoch", fontsize=12, fontweight="bold")
ax1.set_ylabel("User Invariant Points", fontsize=11, color=sns.color_palette()[0])
ax2.set_ylabel("Vault Points", fontsize=11, color=sns.color_palette()[1])
ax3.set_ylabel("Epoch Ratio", fontsize=11, color=sns.color_palette()[3])

# axes
ax1.tick_params(axis="y", labelcolor=sns.color_palette()[0])
ax2.tick_params(axis="y", labelcolor=sns.color_palette()[1])
ax3.tick_params(axis="y", labelcolor=sns.color_palette()[3])

# Set x-axis ticks to show epoch values
ax1.set_xticks(x)
# ax1.set_xticklabels(x, rotation=45 if len(x) > 15 else 0)

# legend - combine all three
lines_labels = [
    ax1.get_legend_handles_labels(),
    ax2.get_legend_handles_labels(),
    ax3.get_legend_handles_labels(),
]
lines, labels = [sum(lol, []) for lol in zip(*lines_labels)]
ax1.legend(lines, labels, loc="upper left", framealpha=0.9)

plt.suptitle(
    "hwHYPE Invariant Points (Bars) vs Epoch Ratio (Line) vs Vault Points (Bars)",
    fontsize=14,
    fontweight="bold",
)
wallet_invariant = fmt_number(wallet_total.select("total_invariant").collect().item())
wallet_points = fmt_number(wallet_total.select("total_points").collect().item())

plt.title(
    f"Wallet Address: {WALLET_ADDRESS}\nhwHYPE Invariant: {wallet_invariant}\nHyperLend Points: {wallet_points}",
    fontsize=10,
    fontweight="bold",
)

plt.tight_layout()
plt.savefig(
    "./analysis/hyperlend_airdrop/viz/one_wallet.png", dpi=100, bbox_inches="tight"
)
