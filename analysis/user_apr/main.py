from loguru import logger
import polars as pl

from analysis.user_apr.plot_helpers.dist import plot_dist
from analysis.user_apr.plot_helpers.user import plot_user
from cache.proxy import get_account_endpoint_data
from calc.pendle import process_pendle_yt_cut
from archive.config import (
    DECIMAL_PRECISION,
    TOKEN_SUPPLY,
    TOP_100_REFERRAL_ALLOCATION,
    HWHYPE_BONUS_ALLOCATION,
    DEFI_ALLOCATION,
)
from utils.checksum import safe_checksum_address

# export PYTHONPATH=$PYTHONPATH:$(pwd)
TEST_WALLET = "0xFee2D4498085581DDE097b9924E4E3544682D767"
TEST_WALLET = "0xaF7FD67AE6B3E25F83291D5600fBe3B776EEa4d3"
TEST_WALLET = safe_checksum_address(TEST_WALLET)
FDV_LOW = 10_000_000
FDV_HIGH = 50_000_000
TOTAL_SUPPLY = TOKEN_SUPPLY
# TOTAL_ALLOCATION = DEFI_ALLOCATION + HWHYPE_BONUS_ALLOCATION + TOP_100_REFERRAL_ALLOCATION
TOKEN_PRICE_FDV_LOW = FDV_LOW / TOTAL_SUPPLY
TOKEN_PRICE_FDV_HIGH = FDV_HIGH / TOTAL_SUPPLY

logger.info(f"TOKEN_PRICE_FDV_LOW: {TOKEN_PRICE_FDV_LOW}")
logger.info(f"TOKEN_PRICE_FDV_HIGH: {TOKEN_PRICE_FDV_HIGH}")


dist_df = (
    pl.read_csv("export/final_distributed_summary.csv", infer_schema_length=0)
    .with_columns(
        (pl.col("defi_hwave_wei").cast(pl.Decimal) / (10**18)).alias("defi_hwave"),
    )
    .with_columns(
        (pl.col("defi_hwave") / pl.col("defi_wave")).alias("tokens_per_defi_wave")
    )
    .select("wallet_address", "defi_wave", "defi_hwave", "tokens_per_defi_wave")
)

logger.info(f"dist_df: {dist_df.filter(pl.col('wallet_address') == TEST_WALLET)}")

hwhype_hist_df = get_account_endpoint_data("hwhype_999", historical=True)
hwhlp_hist_df = get_account_endpoint_data("hwhlp_999", historical=True)
hist_df = (
    pl.concat([hwhype_hist_df, hwhlp_hist_df])
    .select(
        "wallet_address",
        "protocol_id",
        "sub_protocol_id",
        "date",
        "points",
        "latest_balance",
        "latest_usd_balance",
    )
    .with_columns(
        [
            pl.col("points")
            .str.extract(r'"point_id":"wave","points":"([^"]*)"')
            .cast(pl.Float64)
            .fill_null(0.0)
            .alias("wave"),
        ]
    )
    .drop("points")
    .filter(pl.col("wave") > 0)
    .cast(
        {
            "date": pl.Datetime,
            "latest_balance": pl.Float64,
            "latest_usd_balance": pl.Float64,
        }
    )
    .with_columns(
        (pl.col("protocol_id") + ":" + pl.col("sub_protocol_id")).alias(
            "protocol_sub_protocol"
        )
    )
)
hist_df = process_pendle_yt_cut(hist_df)

# filter out low tvl
hist_df = hist_df.filter(pl.col("latest_usd_balance") > 1000)
# hist_df = hist_df.filter(~(pl.col("protocol_id").str.contains("pendleyt")))

with_tokens_df = hist_df.join(
    dist_df.select("wallet_address", "tokens_per_defi_wave"), on="wallet_address"
).with_columns((pl.col("wave") * pl.col("tokens_per_defi_wave")).alias("tokens"))

# t_df = with_tokens_df.filter(pl.col('wallet_address') == TEST_WALLET)
# t_df.sort("protocol_id", "sub_protocol_id","date").write_csv("analysis/user_apr/csv/tokens.csv")
# logger.info(f"with_tokens_df: {t_df}")


daily_usd_df = (
    with_tokens_df.group_by(
        ["wallet_address", "date"]
    )  # , "protocol_id", "sub_protocol_id", "protocol_sub_protocol"])
    .agg(
        pl.col("latest_usd_balance").sum().alias("total_usd_balance"),
        pl.col("tokens").sum().alias("total_tokens"),
        pl.col("wave").sum().alias("total_wave"),
    )
    .with_columns(
        pl.col("total_usd_balance")
        .cum_sum()
        .over("wallet_address", order_by="date")
        .alias("cum_usd_balance"),
        pl.col("total_tokens")
        .cum_sum()
        .over("wallet_address", order_by="date")
        .alias("cum_tokens"),
        pl.col("total_wave")
        .cum_sum()
        .over("wallet_address", order_by="date")
        .alias("cum_wave"),
    )
    .sort(["wallet_address", "date"])
)
# logger.info(f"daily_usd_df: {daily_usd_df.filter(pl.col('wallet_address') == TEST_WALLET)}")

daily_agg_df = (
    daily_usd_df.group_by("date", "wallet_address")
    .agg(
        pl.col("total_usd_balance").sum().alias("total_usd_balance"),
        # pl.col("cum_usd_balance").sum().alias("cum_usd_balance"),
        pl.col("total_tokens").sum().alias("total_tokens"),
        # pl.col("cum_tokens").sum().alias("cum_tokens"),
        pl.col("total_wave").sum().cast(pl.Float64).alias("total_wave"),
        # pl.col("cum_wave").sum().alias("cum_wave"),
    )
    .sort(["wallet_address", "date"])
)

# daily_agg_df.filter(pl.col('wallet_address') == TEST_WALLET).write_csv("analysis/user_apr/csv/tokens.csv")

fdv_df = daily_agg_df.with_columns(
    (
        pl.col("total_tokens")
        * pl.lit(TOKEN_PRICE_FDV_LOW * 365)
        / pl.col("total_usd_balance")
    )
    # .clip(upper_bound=10)
    .alias("apr_fdv_low"),
    (
        pl.col("total_tokens")
        * pl.lit(TOKEN_PRICE_FDV_HIGH * 365)
        / pl.col("total_usd_balance")
    )
    # .clip(upper_bound=10)
    .alias("apr_fdv_high"),
)


plot_user(fdv_df, with_tokens_df, TEST_WALLET)
plot_dist(fdv_df)

# # test_df = daily_usd_df.filter(pl.col("wallet_address") == TEST_WALLET)

# # logger.info(f"hist_df: {hist_df.head(10)}")
