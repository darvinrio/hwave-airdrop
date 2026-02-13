from typing import Tuple

import polars as pl


def identify_suspicious_patterns(
    df: pl.DataFrame, weighted_edges: pl.DataFrame
) -> Tuple[pl.DataFrame, pl.DataFrame, pl.DataFrame]:
    """
    Identify addresses involved in circular transfers or one-to-many patterns
    that could indicate sybil behavior.
    """

    # Find circular transfers (A->B and B->A)
    circular_pairs = weighted_edges.join(
        weighted_edges.select(
            [
                pl.col("sender").alias("receiver_check"),
                pl.col("receiver").alias("sender_check"),
            ]
        ),
        left_on=["sender", "receiver"],
        right_on=["receiver_check", "sender_check"],
        how="inner",
    )

    # Find one-to-many patterns (addresses sending to many recipients)
    high_outdegree = (
        weighted_edges.group_by("sender")
        .agg(
            [
                pl.col("receiver").count().alias("recipients_count"),
                pl.col("weight").sum().alias("total_sent"),
            ]
        )
        .filter(pl.col("recipients_count") >= 10)  # Threshold for "many"
    )

    # Find many-to-one patterns (addresses receiving from many senders)
    high_indegree = (
        weighted_edges.group_by("receiver")
        .agg(
            [
                pl.col("sender").count().alias("senders_count"),
                pl.col("weight").sum().alias("total_received"),
            ]
        )
        .filter(pl.col("senders_count") >= 10)
    )

    return circular_pairs, high_outdegree, high_indegree
