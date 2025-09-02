import polars as pl


def create_weighted_edges(df: pl.DataFrame) -> pl.DataFrame:
    weighted_edges = df.group_by(["sender", "receiver"]).agg(
        pl.col("amt").sum().fill_null(0).alias("weight"),
        pl.lit("HYPE").alias("symbol"),
        # pl.col("txs").sum().alias("transaction_count"),
    )
    return weighted_edges
