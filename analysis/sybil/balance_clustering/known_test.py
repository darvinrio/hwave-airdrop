import polars as pl

known_df: pl.DataFrame = pl.concat(
    [
        pl.read_csv("sources/csv/sybil/dune_eth.csv"),
        pl.read_csv("sources/csv/sybil/sentio_hyperevm.csv"),
    ]
)

dbs_clusters_df = pl.read_csv("analysis/sybil/balance_clustering/dbscan_clusters.csv")

merged_df = known_df.join(
    dbs_clusters_df,
    left_on=pl.col("wallet_address").str.to_lowercase(),
    right_on=pl.col("address").str.to_lowercase(),
    how="left",
)

merged_df.write_csv("analysis/sybil/balance_clustering/known_test.csv")
