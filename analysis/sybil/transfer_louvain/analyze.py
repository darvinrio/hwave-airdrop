import polars as pl


def analyze_communities(partition, df: pl.DataFrame, suspicious_addresses=None):
    """
    Analyze the detected communities for potential sybil clusters.
    """
    # Convert partition to Polars dataframe for analysis
    community_df = pl.DataFrame(
        {"address": list(partition.keys()), "community": list(partition.values())}
    )

    # Get community sizes
    community_sizes = (
        community_df.group_by("community")
        .agg(
            [
                pl.col("address").count().alias("size"),
                pl.col("address").alias("addresses"),
            ]
        )
        .sort("size", descending=True)
    )

    # Join with original transaction data to get activity stats per community
    sender_stats = (
        df.join(community_df, left_on="sender", right_on="address", how="inner")
        .group_by("community")
        .agg(
            [
                pl.col("amount").sum().alias("total_sent"),
                pl.col("amount").count().alias("tx_count"),
            ]
        )
    )

    community_analysis = community_sizes.join(sender_stats, on="community", how="left")

    return community_analysis, community_df
