import polars as pl
from loguru import logger
import datetime

from cache.proxy import get_account_endpoint_data
from calc import destruct
from s2_config import (
    CACHE_DIR,
    HWUSD_END_SNAPSHOT_DATE,
    HWUSD_SNAPSHOT_DATE,
    HWUSD_SNAPSHOT_DATE_START,
    REFRESH,
    HWUSD_THRESHOLD,
)

BALANCE_SCALING_DF = pl.DataFrame(
    [
        {"protocol_id": "hwusd_999", "scaling": 1},
        {"protocol_id": "hwusd_1", "scaling": 1},
        {"protocol_id": "hwusd_8453", "scaling": 1},
        {"protocol_id": "projectx_hwusd_usdt0_200_999", "scaling": 1},
    ]
)

# @TODO: Update the date to the current date when running the script
TODAY = datetime.datetime.strptime(
    HWUSD_END_SNAPSHOT_DATE, "%Y-%m-%d %H:%M:%S"
).isoformat()
hwusd_snapshot = datetime.datetime.strptime(HWUSD_SNAPSHOT_DATE, "%Y-%m-%d %H:%M:%S")
hwusd_snapshot_start = datetime.datetime.strptime(
    HWUSD_SNAPSHOT_DATE_START, "%Y-%m-%d %H:%M:%S"
)


def get_hwusd_eligible() -> pl.DataFrame:

    # fetch hwusd historical data
    hwusd_hist_df = get_account_endpoint_data(
        "hwusd_999", historical=True, refresh=REFRESH, cache_dir=CACHE_DIR
    )
    hwusd_hist_df.write_csv("output/7a_hwusd_hist_df.csv")
    hwusd_hist_df = hwusd_hist_df.with_columns(
        pl.lit("hwusd").alias("base_asset")
    ).filter(pl.col("date") <= TODAY)
    # destruct the points in the historical dataframe
    points_df = (
        destruct.destruct_points(hwusd_hist_df, historical=True)
        .group_by("wallet_address")
        .agg(
            # sum of hwusd_invariant before snapshot date
            (
                pl.when(
                    (pl.col("date") <= hwusd_snapshot)
                    & (pl.col("date") >= hwusd_snapshot_start)
                )
                .then(pl.col("hwusd_invariant"))
                .otherwise(0.0)
            )
            .sum()
            .alias("hwusd_invariant_before_snapshot"),
        )
    )

    hwusd_hist_df = (
        hwusd_hist_df.select(
            "wallet_address",
            "date",
            "latest_usd_balance",
            "latest_balance",
            "protocol_id",
        )
        .cast(
            {
                "date": pl.Datetime,
                "latest_usd_balance": pl.Decimal(None, 6),
            }
        )
        .join(BALANCE_SCALING_DF, on="protocol_id", how="left")
        .with_columns(
            (pl.col("latest_usd_balance") * pl.col("scaling")).alias(
                "latest_balance_scaled"
            )
        )
    )
    # total by wallet_address and date
    total_hwusd_hist_df = hwusd_hist_df.group_by(["wallet_address", "date"]).agg(
        pl.col("latest_balance_scaled").sum().alias("total_latest_balance_scaled")
    )
    # snapshot balance
    snapshot_dist_df = total_hwusd_hist_df.filter(
        (pl.col("date") == hwusd_snapshot)
    ).select("wallet_address", "total_latest_balance_scaled")

    # join the balances
    total_hwusd_hist_df = (
        total_hwusd_hist_df.join(
            snapshot_dist_df,
            on="wallet_address",
            how="left",
            suffix="_snapshot",
        )
        .with_columns(
            pl.col("total_latest_balance_scaled_snapshot")
            .fill_null(0.0)
            .alias("total_latest_balance_scaled_snapshot")
        )
        .with_columns(
            (pl.col("total_latest_balance_scaled_snapshot") * pl.lit(HWUSD_THRESHOLD))
            # .cast(pl.Decimal(None, 6))
            .alias("total_latest_balance_scaled_snapshot")
        )
    )

    # if date < hwusd_snapshot set 1, else set 1 if total_latest_balance_scaled >= total_latest_balance_scaled_snapshot
    total_hwusd_hist_df = total_hwusd_hist_df.with_columns(
        pl.when(pl.col("total_latest_balance_scaled_snapshot") == 0)
        .then(pl.lit(0))
        .otherwise(
            pl.when(pl.col("date") < hwusd_snapshot)
            .then(pl.lit(1))
            .otherwise(
                pl.when(
                    pl.col("total_latest_balance_scaled")
                    >= pl.col("total_latest_balance_scaled_snapshot")
                )
                .then(pl.lit(1))
                .otherwise(pl.lit(0))
            )
        )
        .alias("eligible")
    )

    # boolean sum of eligible
    eligible_df = total_hwusd_hist_df.group_by("wallet_address").agg(
        pl.col("eligible").cast(pl.Boolean).all().alias("hwusd_bonus_eligibility")
    )
    df = (
        eligible_df.join(points_df, on="wallet_address", how="left")
        .fill_null(0)
        .with_columns(
            (
                pl.col("hwusd_bonus_eligibility")
                .cast(pl.Int8)
                .cast(pl.Decimal(None, 0))
                * pl.col("hwusd_invariant_before_snapshot")
            ).alias("eligible_hwusd_invariant")
        )
    )

    return df