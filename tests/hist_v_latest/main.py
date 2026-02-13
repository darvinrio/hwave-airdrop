import polars as pl
from loguru import logger
from s2_config import DECIMAL_PRECISION

from cache.proxy import get_account_endpoint_data

# export PYTHONPATH=$PYTHONPATH:$(pwd)
TEST_WALLET = "0xFee2D4498085581DDE097b9924E4E3544682D767"

hwhype_hist_df = get_account_endpoint_data("hwhype_999", historical=True)
hwhlp_hist_df = get_account_endpoint_data("hwhlp_999", historical=True)
hwusd_hist_df = get_account_endpoint_data("hwusd_999", historical=True)
hist_df = (
    pl.concat([hwhype_hist_df, hwhlp_hist_df])
    .select(
        "wallet_address",
        "protocol_id",
        "sub_protocol_id",
        "date",
        "points",
        "latest_usd_balance",
    )
    .with_columns(
        [
            pl.col("points")
            .str.extract(r'"point_id":"wave_s2","points":"([^"]*)"')
            .cast(pl.Float64)
            .cast(pl.Decimal(None, DECIMAL_PRECISION))
            .fill_null(0.0)
            .alias("wave"),
        ]
    )
    .drop("points")
    .cast(
        {
            "date": pl.Datetime,
            "latest_usd_balance": pl.Float64,
        }
    )
    .with_columns(
        (pl.col("protocol_id") + ":" + pl.col("sub_protocol_id")).alias(
            "protocol_sub_protocol"
        )
    )
)

sum_df = hist_df.group_by(
    "wallet_address",
    "protocol_id",
    "sub_protocol_id",
).agg(pl.col("wave").sum().alias("total_wave"))
t_df = sum_df.sort(
    "wallet_address",
    "protocol_id",
    "sub_protocol_id",
)
# t_df.write_csv("tests/hist_v_latest/csv/sum.csv")

latest_df = pl.concat(
    [
        get_account_endpoint_data("hwhlp_999"),
        get_account_endpoint_data("hwhype_999"),
        get_account_endpoint_data("hwusd_999"),
    ]
)
t2_df = (
    latest_df.select("wallet_address", "protocol_id", "sub_protocol_id", "points")
    .with_columns(
        [
            pl.col("points")
            .str.extract(r'"point_id":"wave_s2","points":"([^"]*)"')
            .cast(pl.Float64)
            .cast(pl.Decimal(None, DECIMAL_PRECISION))
            .fill_null(0.0)
            .alias("wave"),
        ]
    )
    .drop("points")
    .sort(
        "wallet_address",
        "protocol_id",
        "sub_protocol_id",
    )
)
# t2_df.write_csv("tests/hist_v_latest/csv/latest.csv")

j_df = (
    t_df.join(
        t2_df,
        on=["wallet_address", "protocol_id", "sub_protocol_id"],
        how="inner",
        # suffix = ("_hist", "_latest")
    )
    .with_columns(
        (pl.col("total_wave") - pl.col("wave")).alias("wave_diff"),
        (pl.col("total_wave") - pl.col("wave")).abs().alias("abs_wave_diff"),
    )
    .sort("abs_wave_diff", descending=True)
)
# j_df = j_df.filter(pl.col('wallet_address') == TEST_WALLET)
# j_df = j_df.head(100)
logger.info(f"joined df: {j_df.head(10)}")
j_df.write_csv("tests/hist_v_latest/csv/joined.csv")
logger.info(j_df.select("abs_wave_diff").sum())
