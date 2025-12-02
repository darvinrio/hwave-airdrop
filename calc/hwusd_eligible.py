from jinja2.utils import missing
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

    df = (
        points_df.with_columns(
            pl.col("hwusd_invariant_before_snapshot").alias("eligible_hwusd_invariant"),
            pl.lit(1).alias("hwusd_bonus_eligibility"),
        )
        .select("wallet_address", "eligible_hwusd_invariant", "hwusd_bonus_eligibility")
        .filter(pl.col("eligible_hwusd_invariant").gt(0))
    )
    df.write_csv("output/7b_hwusd_eligible.csv")

    badge_df = pl.read_csv("sources/csv/multiplier_sources/hwusd.csv")
    missing_df = badge_df.filter(
        ~pl.col("wallet_address").is_in(
            df.select("wallet_address").unique().to_series().to_list()
        )
    )
    logger.warning(f"Missing {len(missing_df)} wallets from hwUSD badges")
    missing_df.write_csv("output/7c_hwusd_missing.csv")
    overflow_df = df.filter(
        ~pl.col("wallet_address").is_in(
            badge_df.select("wallet_address").unique().to_series().to_list()
        )
    )
    logger.warning(f"Overflow {len(overflow_df)} wallets from hwUSD badges")
    overflow_df.write_csv("output/7d_hwusd_overflow.csv")

    return df
