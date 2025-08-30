import polars as pl


def analyze_communities(partition, original_data):
    """
    Analyze the detected communities
    """
    # Convert partition to DataFrame for easier analysis
    community_df = pl.DataFrame(
        {
            "wallet_address": list(partition.keys()),
            "community": list(partition.values()),
        }
    )

    # Join with original data to analyze balance patterns by community
    analysis = (
        original_data.join(community_df, on="wallet_address")
        .group_by("community")
        .agg(
            [
                # pl.col("balances").mean().alias("avg_balance"),
                # pl.col("balances").std().alias("std_balance"),
                pl.col("wallet_address").n_unique().alias("wallet_count"),
                # pl.col("defi_hwave").mean().alias("avg_defi_hwave"),
                # pl.col("defi_hwave").min().alias("min_defi_hwave"),
                # pl.col("defi_hwave").max().alias("max_defi_hwave"),
                # pl.col("wave").sum().alias("total_wave"),
            ]
        )
        .sort("wallet_count", descending=True)
    )

    return community_df, analysis
