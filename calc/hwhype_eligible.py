import datetime

import polars as pl
from loguru import logger
from s2_config import (
    CACHE_DIR,
    HWHYPE_END_SNAPSHOT_DATE,
    HWHYPE_SNAPSHOT_DATE,
    HWHYPE_SNAPSHOT_DATE_START,
    REFRESH,
    THRESHOLD,
)

from cache.proxy import get_account_endpoint_data
from calc import destruct
from utils.checksum import safe_checksum_address

BALANCE_SCALING_DF = pl.DataFrame(
    [
        {"protocol_id": "hwhype_999", "scaling": 1},
        {"protocol_id": "pendlesy_hwhype_999", "scaling": 1},
        {"protocol_id": "pendlelp_hwhype_20261218_999", "scaling": 2.2},
        {"protocol_id": "pendlept_hwhype_20261218_999", "scaling": 1},
        {"protocol_id": "pendleyt_hwhype_20261218_999", "scaling": 0.1},
    ]
)

# @TODO: Update the date to the current date when running the script
TODAY = datetime.datetime.strptime(
    HWHYPE_END_SNAPSHOT_DATE, "%Y-%m-%d %H:%M:%S"
).isoformat()
hwhype_snapshot = datetime.datetime.strptime(HWHYPE_SNAPSHOT_DATE, "%Y-%m-%d %H:%M:%S")
hwhype_snapshot_start = datetime.datetime.strptime(
    HWHYPE_SNAPSHOT_DATE_START, "%Y-%m-%d %H:%M:%S"
)


def get_hwhype_eligible() -> pl.DataFrame:
    # get savethewhalescampaign wallets
    campaign_df = pl.read_csv(
        "sources/csv/campaign/savethewhales_hwhype_campaign.csv"
    ).with_columns(
        pl.col("wallet_address").map_elements(
            safe_checksum_address, return_dtype=pl.String
        )
    )
    campaign_wallets = campaign_df.select("wallet_address").unique().to_series()

    # fetch hwhype historical data
    hwhype_hist_df = get_account_endpoint_data(
        "hwhype_999", historical=True, refresh=REFRESH, cache_dir=CACHE_DIR
    ).filter(pl.col("wallet_address").is_in(campaign_wallets))
    logger.warning("only the following had hwhype positions")
    logger.warning(
        hwhype_hist_df.select("wallet_address").unique().to_series().to_list()
    )
    hwhype_hist_df.write_csv("output/7a_hwhype_hist_df.csv")
    hwhype_hist_df = hwhype_hist_df.with_columns(
        pl.lit("hwhype").alias("base_asset")
    ).filter(pl.col("date") <= TODAY)
    # destruct the points in the historical dataframe
    points_df = (
        destruct.destruct_points(hwhype_hist_df, historical=True)
        .group_by("wallet_address")
        .agg(
            # sum of hype_invariant before snapshot date
            (
                pl.when(
                    (pl.col("date") <= hwhype_snapshot)
                    & (pl.col("date") >= hwhype_snapshot_start)
                )
                .then(pl.col("hwhype_invariant"))
                .otherwise(0.0)
            )
            .sum()
            .alias("hype_invariant_before_snapshot"),
        )
    )

    hwhype_hist_df = (
        hwhype_hist_df.select(
            "wallet_address",
            "date",
            "latest_balance",
            "protocol_id",
        )
        .cast(
            {
                "date": pl.Datetime,
                "latest_balance": pl.Decimal(None, 18),
            }
        )
        .join(BALANCE_SCALING_DF, on="protocol_id", how="left")
        .with_columns(
            (pl.col("latest_balance") * pl.col("scaling")).alias(
                "latest_balance_scaled"
            )
        )
    )
    # total by wallet_address and date
    total_hwhype_hist_df = hwhype_hist_df.group_by(["wallet_address", "date"]).agg(
        pl.col("latest_balance_scaled").sum().alias("total_latest_balance_scaled")
    )
    # snapshot balance
    snapshot_dist_df = total_hwhype_hist_df.filter(
        (pl.col("date") == hwhype_snapshot)
    ).select("wallet_address", "total_latest_balance_scaled")

    # join the balances
    total_hwhype_hist_df = (
        total_hwhype_hist_df.join(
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
            (pl.col("total_latest_balance_scaled_snapshot") * pl.lit(THRESHOLD))
            # .cast(pl.Decimal(None, 6))
            .alias("total_latest_balance_scaled_snapshot")
        )
    )

    # if date < hwhype_snapshot set 1, else set 1 if total_latest_balance_scaled >= total_latest_balance_scaled_snapshot
    total_hwhype_hist_df = total_hwhype_hist_df.with_columns(
        pl.when(pl.col("total_latest_balance_scaled_snapshot") == 0)
        .then(pl.lit(0))
        .otherwise(
            pl.when(pl.col("date") < hwhype_snapshot)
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
    eligible_df = total_hwhype_hist_df.group_by("wallet_address").agg(
        pl.col("eligible").cast(pl.Boolean).all().alias("hwhype_bonus_eligibility")
    )
    df = (
        eligible_df.join(points_df, on="wallet_address", how="left")
        .fill_null(0)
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
