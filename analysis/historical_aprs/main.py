from datetime import datetime

import polars as pl
from loguru import logger

from cache.proxy import get_lazy_account_endpoint_data
from calc.destruct import destruct_points_lazy
from hyperlend_config import DECIMAL_PRECISION

# export PYTHONPATH=$PYTHONPATH:$(pwd)

S1_END_DATE = datetime(2025, 8, 29)
S2_END_DATE = datetime(2025, 11, 21)
TOKEN_PRICE = 0.0002
TEST_WALLET = "0xaF7FD67AE6B3E25F83291D5600fBe3B776EEa4d3"

# load airdrops data
s2_dist_df = (
    pl.scan_csv("export/final_distributed_summary.csv", infer_schema_length=0)
    .with_columns(
        (pl.col("defi_hwave_wei").cast(pl.Decimal) / (10**18)).alias("defi_hwave")
    )
    .with_columns(
        (pl.col("defi_hwave") / pl.col("defi_wave")).alias("tokens_per_defi_wave")
    )
    .select("wallet_address", "defi_wave", "defi_hwave", "tokens_per_defi_wave")
)
s1_dist_df = (
    pl.scan_csv("export/final_distributed_summary_s1.csv", infer_schema_length=0)
    .with_columns(
        (pl.col("defi_hwave_wei").cast(pl.Decimal) / (10**18)).alias("defi_hwave")
    )
    .with_columns(
        (pl.col("defi_hwave") / pl.col("defi_wave")).alias("tokens_per_defi_wave")
    )
    .select("wallet_address", "defi_wave", "defi_hwave", "tokens_per_defi_wave")
)

# load user historical data
hwhype_hist_df = get_lazy_account_endpoint_data(
    "hwhype_999", historical=True
).with_columns(
    pl.lit("hwhype").alias("base_asset"),
    pl.col("date").str.to_datetime("%Y-%m-%dT%H:%M:%SZ").alias("date"),
)
hwhlp_hist_df = get_lazy_account_endpoint_data(
    "hwhlp_999", historical=True
).with_columns(
    pl.lit("hwhlp").alias("base_asset"), pl.col("date").str.to_datetime().alias("date")
)
hwusd_hist_df = get_lazy_account_endpoint_data(
    "hwusd_999", historical=True
).with_columns(
    pl.lit("hwusd").alias("base_asset"),
    pl.col("date").str.to_datetime("%Y-%m-%dT%H:%M:%SZ").alias("date"),
)
# logger.debug(hwhype_hist_df.head().collect())
# logger.debug(hwhlp_hist_df.head().collect())
# logger.debug(hwusd_hist_df.head().collect())
concat_hist_df = pl.concat([hwhype_hist_df, hwhlp_hist_df, hwusd_hist_df], how="align")
hist_df = (
    destruct_points_lazy(concat_hist_df)
    .with_columns(
        (pl.col("latest_usd_balance").cast(pl.Decimal(None, DECIMAL_PRECISION))),
        # (pl.col("date").cast(pl.Datetime("ms")))
    )
    # filter low balances
    .filter(pl.col("latest_usd_balance") > 100)
    # filter pendleyt
    .filter(~(pl.col("protocol_id").str.contains("pendleyt")))
)

user_historical_df = hist_df.group_by("wallet_address", "date").agg(
    [
        pl.col("hwhype_invariant").sum().alias("hwhype_invariant"),
        pl.col("hwhlp_invariant").sum().alias("hwhlp_invariant"),
        pl.col("hwusd_invariant").sum().alias("hwusd_invariant"),
        pl.col("wave").sum().alias("wave"),
        pl.col("wave_s2").sum().alias("wave_s2"),
        pl.col("wave_s3").sum().alias("wave_s3"),
        pl.col("latest_usd_balance").sum().alias("latest_usd_balance"),
    ]
)

# merge airdrops data with user historical data
with_airdrop_df = (
    (
        user_historical_df.join(
            s2_dist_df, on="wallet_address", how="left", suffix="_s2"
        ).join(s1_dist_df, on="wallet_address", how="left", suffix="_s1")
    )
    .rename(
        {
            "defi_wave": "defi_wave_s2",
            "defi_hwave": "defi_hwave_s2",
            "tokens_per_defi_wave": "tokens_per_defi_wave_s2",
        }
    )
    .with_columns(
        pl.when(pl.col("date").lt(S1_END_DATE))
        .then(pl.col("tokens_per_defi_wave_s1"))
        .when(pl.col("date").lt(S2_END_DATE))
        .then(pl.col("tokens_per_defi_wave_s2"))
        .alias("tokens_per_defi_wave")
    )
    .drop(
        "defi_wave_s1",
        "defi_hwave_s1",
        "tokens_per_defi_wave_s1",
        "defi_wave_s2",
        "defi_hwave_s2",
        "tokens_per_defi_wave_s2",
    )
    .with_columns(
        (pl.col("tokens_per_defi_wave") * pl.sum_horizontal("wave", "wave_s2")).alias(
            "tokens"
        )
    )
    .with_columns((pl.col("tokens") * TOKEN_PRICE).alias("tokens_usd"))
    .with_columns(
        (pl.col("tokens_usd") * 365 / pl.col("latest_usd_balance")).alias("aprs")
    )
)

logger.info(with_airdrop_df.head().collect())
with_airdrop_df.filter(pl.col("wallet_address").eq(TEST_WALLET)).sort(
    "date", descending=True
).head(1000).collect().write_csv("analysis/historical_aprs/test.csv")

# plot the test wallets APR
