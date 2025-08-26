import polars as pl
from loguru import logger
import datetime

from cache.proxy import get_account_endpoint_data
from calc import destruct
from config import (
    CACHE_DIR,
    HWHYPE_END_SNAPSHOT_DATE,
    HWHYPE_SNAPSHOT_DATE,
    REFRESH,
    THRESHOLD,
)

# @TODO: Update the date to the current date when running the script
TODAY = datetime.datetime.strptime(
    HWHYPE_END_SNAPSHOT_DATE, "%Y-%m-%d %H:%M:%S"
).isoformat()
hwhype_snapshot = datetime.datetime.strptime(HWHYPE_SNAPSHOT_DATE, "%Y-%m-%d %H:%M:%S")


def get_hwhype_eligible() -> pl.DataFrame:

    # fetch hwhype historical data
    hwhype_hist_df = get_account_endpoint_data(
        "hwhype_999", historical=True, refresh=REFRESH, cache_dir=CACHE_DIR
    )
    hwhype_hist_df.write_csv("output/7a_hwhype_hist_df.csv")

    hwhype_hist_df = hwhype_hist_df.with_columns(
        pl.lit("hwhype").alias("base_asset")
    ).filter(pl.col("date") <= TODAY)

    # destruct the points in the historical dataframe
    destructed_df = destruct.destruct_points(hwhype_hist_df, historical=True)

    # get the snapshot
    snapshot_dist_df = destructed_df.filter((pl.col("date") == hwhype_snapshot)).select(
        "wallet_address", "hype_invariant"
    )

    df = (
        # join the snapshot distribution with the destructed dataframe
        destructed_df.join(
            snapshot_dist_df,
            on="wallet_address",
            how="left",
            suffix="_snapshot",
        )
        .with_columns(
            pl.col("hype_invariant_snapshot")
            .fill_null(0.0)
            .alias("hype_invariant_snapshot")
        )
        .with_columns(
            (pl.col("hype_invariant_snapshot") * pl.lit(THRESHOLD)).alias(
                "hype_invariant_snapshot"
            )
        )
    )

    # if snapshot == 0 set 0, else if date < HWHYPE_SNAPSHOT_DATE set 1, else set 1 if hype_invariant >= hype_invariant_snapshot
    df = df.with_columns(
        pl.when(pl.col("hype_invariant_snapshot") == 0)
        .then(pl.lit(0))
        .otherwise(
            pl.when(pl.col("date") < hwhype_snapshot)
            .then(pl.lit(1))
            .otherwise(
                pl.when(pl.col("hype_invariant") >= pl.col("hype_invariant_snapshot"))
                .then(pl.lit(1))
                .otherwise(pl.lit(0))
            )
        )
        .alias("eligible")
    )
    # boolean sum of eligible
    df = (
        df.group_by("wallet_address")
        .agg(
            pl.col("eligible").cast(pl.Boolean).all().alias("hwhype_bonus_eligibility"),
            # sum of hype_invariant before snapshot date
            (
                pl.when(pl.col("date") <= hwhype_snapshot)
                .then(pl.col("hype_invariant"))
                .otherwise(0.0)
            )
            .sum()
            .alias("hype_invariant_before_snapshot"),
        )
        .with_columns(
            (
                pl.col("hwhype_bonus_eligibility")
                .cast(pl.Int8)
                .cast(pl.Decimal(None, 0))
                * pl.col("hype_invariant_before_snapshot")
            ).alias("eligible_hype_invariant")
        )
    )

    return df
