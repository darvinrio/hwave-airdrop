import datetime
import polars as pl
from loguru import logger

from analysis.hwusd_bal_bonus.helper.dist import plot_dist
from analysis.hwusd_bal_bonus.helper.stats import compare, log_stats
from analysis.hwusd_bal_bonus.helper.user import plot_user
from s2_config import HWUSD_END_SNAPSHOT_DATE, HWUSD_SNAPSHOT_DATE, HWUSD_THRESHOLD

# export PYTHONPATH=$PYTHONPATH:$(pwd)

TEST_WALLET = "0xB3bC199DD8daffDE02Fe6ABaa024624CfA77b69A"

hwusd_snapshot = datetime.datetime.strptime(HWUSD_SNAPSHOT_DATE, "%Y-%m-%d %H:%M:%S")

BALANCE_SCALING_DF = pl.DataFrame(
    [
        {"protocol_id": "hwusd_999", "scaling": 1},
        {"protocol_id": "hwusd_1", "scaling": 1},
        {"protocol_id": "hwusd_8453", "scaling": 1},
        {"protocol_id": "projectx_hwusd_usdt0_200_999", "scaling": 1},
    ]
)

# TODAY = datetime.date.today().isoformat()
TODAY = datetime.datetime.strptime(
    HWUSD_END_SNAPSHOT_DATE, "%Y-%m-%d %H:%M:%S"
).isoformat()

hwusd_hist_df = (
    pl.read_csv("cache/data/1_hwusd_999__endpoint_account_historical_staging.csv")
    .with_columns(pl.lit("hwusd").alias("base_asset"))
    .filter(pl.col("date") <= TODAY)
)
# breakdown by protocol_id and sub_protocol_id
hwusd_hist_df = (
    hwusd_hist_df.select(
        "wallet_address",
        "date",
        "latest_balance",
        "latest_usd_balance",
        "protocol_id",
        "sub_protocol_id",
    )
    .cast(
        {
            "date": pl.Datetime,
        }
    )
    .join(BALANCE_SCALING_DF, on="protocol_id", how="left")
    .with_columns(
        (pl.col("latest_usd_balance") * pl.col("scaling")).alias(
            "latest_balance_scaled"
        )
    )
)
# logger.debug(f"hwusd_hist_df: {hwusd_hist_df.head(5)}")
# total by wallet_address and date
total_hwusd_hist_df = hwusd_hist_df.group_by(["wallet_address", "date"]).agg(
    pl.col("latest_balance_scaled").sum().alias("total_latest_balance_scaled")
)

# snapshot balance
snapshot_dist_df = total_hwusd_hist_df.filter(
    (pl.col("date") == hwusd_snapshot)
).select("wallet_address", "total_latest_balance_scaled")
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
total_hwusd_hist_df = total_hwusd_hist_df.with_columns(
    pl.col("eligible")
    .cast(pl.Boolean)
    .all()
    .over("wallet_address")
    .alias("eligible_sum"),
    # (
    #     pl.when(pl.col("date") <= hwusd_snapshot)
    #     .then(pl.col("total_latest_balance_scaled"))
    #     .otherwise(0.0)
    # )
    # .sum()
    # .over("wallet_address")
    # .alias("total_latest_balance_scaled_before_snapshot"),
)


plot_user(hwusd_hist_df, total_hwusd_hist_df, TEST_WALLET)
plot_dist(total_hwusd_hist_df)
log_stats(total_hwusd_hist_df)
compare(total_hwusd_hist_df)
