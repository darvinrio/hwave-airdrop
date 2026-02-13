import matplotlib.pyplot as plt
import polars as pl
import seaborn as sns
from loguru import logger

from utils.millify import fmt_number


def create_wallet_plot(
    wallet_address: str, ax1, point_df: pl.LazyFrame, hist_df: pl.LazyFrame
):
    """
    Create a plot for a single wallet address on the provided axes.

    Args:
        wallet_address: The wallet address to plot
        ax1: The matplotlib axes to plot on
        point_df: LazyFrame with point distribution data
        hist_df: LazyFrame with historical distribution data
    """
    # Filter and prepare data for this wallet
    wallet_hist = hist_df.filter(pl.col("wallet_address") == wallet_address)

    # Aggregate per wallet-epoch
    wallet_epoch = wallet_hist.group_by(["wallet_address", "epoch", "ratio"]).agg(
        [
            pl.col("hwhype_invariant").sum().alias("epoch_invariant"),
            pl.col("points").sum().alias("epoch_points"),
        ]
    )

    # Aggregate per wallet
    wallet_total = wallet_epoch.group_by(["wallet_address"]).agg(
        [
            pl.col("epoch_invariant").sum().alias("total_invariant"),
            pl.col("epoch_points").sum().alias("total_points"),
        ]
    )

    # Calculate epoch weightage
    wallet_epoch_weights = (
        wallet_epoch.join(wallet_total, on="wallet_address", how="left")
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

    full_df = point_df.join(wallet_epoch_weights, on="epoch", how="left").collect()

    # Extract data
    x = full_df.select("epoch").to_series().to_numpy()
    # epoch_invariant = full_df.select("epoch_invariant").to_series().to_numpy()
    # total_points = full_df.select("totalPoints").to_series().to_numpy()
    ratio = full_df.select("ratio").to_series().to_numpy()

    # Plot bars on left axis
    # bars1 = ax1.bar(
    #     x=x - width / 2,
    #     height=epoch_invariant,
    #     width=width,
    #     label="User Invariant Points",
    #     color=sns.color_palette()[0],
    #     alpha=0.8,
    # )

    # Create second y-axis for vault points
    ax2 = ax1.twinx()
    # bars2 = ax2.bar(
    #     x=x + width / 2,
    #     height=total_points,
    #     width=width,
    #     label="Vault Points",
    #     color=sns.color_palette()[1],
    #     alpha=0.8,
    # )

    # Create third y-axis for ratio line
    ax3 = ax1.twinx()
    ax3.spines["right"].set_position(("outward", 60))
    ax3.plot(
        x,
        ratio,
        label="Epoch Ratio",
        color=sns.color_palette()[3],
        linewidth=2.5,
        marker="o",
        markersize=6,
    )

    # Labels
    ax1.set_xlabel("Epoch", fontsize=10, fontweight="bold")
    ax1.set_ylabel("User Invariant", fontsize=9, color=sns.color_palette()[0])
    ax2.set_ylabel("Vault Points", fontsize=9, color=sns.color_palette()[1])
    ax3.set_ylabel("Epoch Ratio", fontsize=9, color=sns.color_palette()[3])

    # Tick colors
    ax1.tick_params(axis="y", labelcolor=sns.color_palette()[0], labelsize=8)
    ax2.tick_params(axis="y", labelcolor=sns.color_palette()[1], labelsize=8)
    ax3.tick_params(axis="y", labelcolor=sns.color_palette()[3], labelsize=8)
    ax1.tick_params(axis="x", labelsize=8)

    # X-axis ticks
    ax1.set_xticks(x)

    # Legend
    lines_labels = [
        ax1.get_legend_handles_labels(),
        ax2.get_legend_handles_labels(),
        ax3.get_legend_handles_labels(),
    ]
    lines, labels = [sum(lol, []) for lol in zip(*lines_labels)]
    ax1.legend(lines, labels, loc="upper left", framealpha=0.9, fontsize=8)

    # Title with wallet stats
    wallet_invariant = fmt_number(
        wallet_total.select("total_invariant").collect().item()
    )
    wallet_points = fmt_number(wallet_total.select("total_points").collect().item())

    ax1.set_title(
        f"{wallet_address[:8]}...{wallet_address[-6:]}\nInvariant: {wallet_invariant} | Points: {wallet_points}",
        fontsize=9,
        fontweight="bold",
    )

    return ax1, ax2, ax3


def plot_multiple_wallets(
    wallet_addresses: list[str],
    output_path: str = "analysis/hyperlend_airdrop/viz/one_wallets.png",
):
    """
    Create a grid of plots for multiple wallet addresses.

    Args:
        wallet_addresses: List of wallet addresses to plot
        output_path: Optional path to save the figure
    """
    # Load data once
    hist_df = pl.scan_csv("output/hyperlend/6_distribution_historical.csv")
    point_df = pl.scan_csv("output/hyperlend/5_ratio.csv")

    # Determine grid size
    n_wallets = len(wallet_addresses)
    n_cols = 2
    n_rows = (n_wallets + n_cols - 1) // n_cols  # Ceiling division

    sns.set_theme(style="dark", font="monospace")
    fig, axes = plt.subplots(n_rows, n_cols, figsize=(24, 6 * n_rows))

    # Handle single row case
    if n_rows == 1:
        axes = axes.reshape(1, -1)

    # Flatten axes for easier iteration
    axes_flat = axes.flatten()

    # Create plots for each wallet
    for idx, wallet_address in enumerate(wallet_addresses):
        create_wallet_plot(wallet_address, axes_flat[idx], point_df, hist_df)

    # Hide unused subplots
    for idx in range(n_wallets, len(axes_flat)):
        axes_flat[idx].set_visible(False)

    plt.suptitle(
        "hwHYPE Invariant Points vs Epoch Ratio vs Vault Points - Multi-Wallet Analysis",
        fontsize=16,
        fontweight="bold",
        y=0.995,
    )

    plt.tight_layout()

    if output_path:
        plt.savefig(output_path, dpi=100, bbox_inches="tight")
        logger.info(f"Saved plot to {output_path}")

    return fig


def plot_single_wallet(
    wallet_address: str,
    output_path: str = "analysis/hyperlend_airdrop/viz/one_wallet.png",
):
    """
    Create a plot for a single wallet address.

    Args:
        wallet_address: Wallet address to plot
        output_path: Optional path to save the figure
    """
    # Load data once
    hist_df = pl.scan_csv("output/hyperlend/6_distribution_historical.csv")
    point_df = pl.scan_csv("output/hyperlend/5_ratio.csv")

    fig, axes = plt.subplots(1, 1, figsize=(12, 6))

    create_wallet_plot(wallet_address, axes, point_df, hist_df)

    if output_path:
        plt.savefig(output_path, dpi=100, bbox_inches="tight")
        logger.info(f"Saved plot to {output_path}")

    return plt


# Usage
if __name__ == "__main__":
    wallet_addresses = [
        "0x30F8b1ECA85868A9b6a31AEA518Dd748b2F6C5A9",
        "0x250B6caA76Cf8C72B8ecD546D78dC096fa8eB824",
        "0x2a87500c79121991Fd162258A4532538D7f6f29b",
        # Add a 4th address if needed
    ]

    plot_multiple_wallets(
        wallet_addresses,
        output_path="./analysis/hyperlend_airdrop/viz/multi_wallet.png",
    )
    plot_single_wallet(
        "0x250B6caA76Cf8C72B8ecD546D78dC096fa8eB824",
        output_path="./analysis/hyperlend_airdrop/viz/one_wallet.png",
    )
