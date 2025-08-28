from loguru import logger
import polars as pl
import altair as alt

from analysis.user_apr.plot_helpers.dist import plot_dist
from analysis.user_apr.plot_helpers.user import plot_user
from cache.proxy import get_account_endpoint_data
from config import (
    DECIMAL_PRECISION,
    TOKEN_SUPPLY,
    TOP_100_REFERRAL_ALLOCATION,
    HWHYPE_BONUS_ALLOCATION,
    DEFI_ALLOCATION,
)

# export PYTHONPATH=$PYTHONPATH:$(pwd)
TEST_WALLET = "0xFee2D4498085581DDE097b9924E4E3544682D767"
FDV_LOW = 10_000_000
FDV_HIGH = 100_000_000
TOTAL_SUPPLY = TOKEN_SUPPLY
# TOTAL_ALLOCATION = DEFI_ALLOCATION + HWHYPE_BONUS_ALLOCATION + TOP_100_REFERRAL_ALLOCATION
TOKEN_PRICE_FDV_LOW = FDV_LOW / TOTAL_SUPPLY
TOKEN_PRICE_FDV_HIGH = FDV_HIGH / TOTAL_SUPPLY

logger.info(f"TOKEN_PRICE_FDV_LOW: {TOKEN_PRICE_FDV_LOW}")
logger.info(f"TOKEN_PRICE_FDV_HIGH: {TOKEN_PRICE_FDV_HIGH}")

scale_down = pl.lit(10**18).cast(pl.Decimal(None,0))

dist_df = (
    pl.read_csv("export/final_distributed_summary.csv", infer_schema_length=0)
    .with_columns(
        ((pl.col("defi_hwave_wei").cast(pl.Decimal(None, 0))) / (scale_down)).alias(
            "defi_hwave"
        ),
    )
    .with_columns(
        (pl.col("defi_hwave") / pl.col("defi_wave").cast(pl.Decimal(None, 6))).cast(pl.Decimal(None, 6)).alias("tokens_per_defi_wave")
    )
    .select("wallet_address", "defi_wave", "defi_hwave", "tokens_per_defi_wave")
)

logger.info(f"dist_df: {dist_df.filter(pl.col('wallet_address') == TEST_WALLET)}")

hwhype_hist_df = get_account_endpoint_data("hwhype_999", historical=True)
hwhlp_hist_df = get_account_endpoint_data("hwhlp_999", historical=True)
hist_df = pl.concat([hwhype_hist_df, hwhlp_hist_df]).select(
        "wallet_address",
        "protocol_id",
        "sub_protocol_id",
        "date",
        "points",
        "latest_usd_balance",
    ).with_columns(
        [
            pl.col("points")
            .str.extract(r'"point_id":"wave","points":"([^"]*)"')
            .cast(pl.Float64)
            .cast(pl.Decimal(None, DECIMAL_PRECISION+2))
            .fill_null(0.0)
            .alias("wave"),
        ]
    ).drop("points").cast(
        {
            "date": pl.Datetime,
            "latest_usd_balance": pl.Float64,
        }
    ).with_columns(
        (pl.col("protocol_id") + ":" + pl.col("sub_protocol_id")).alias(
            "protocol_sub_protocol"
        )
    )

with_tokens_df = hist_df.join(
    dist_df.select("wallet_address", "tokens_per_defi_wave"),
    on = "wallet_address"
).with_columns(
    (pl.col("wave") * pl.col("tokens_per_defi_wave")).alias("tokens")
)

t_df = with_tokens_df.filter(pl.col('wallet_address') == TEST_WALLET)
t_df.sort("protocol_id", "sub_protocol_id","date").write_csv("analysis/user_apr/csv/tokens.csv")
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

logger.info(f"daily_usd_df: {daily_usd_df.filter(pl.col('wallet_address') == TEST_WALLET)}")


# cumu_bal_sum_df = daily_usd_df.group_by("wallet_address").agg(
#     pl.col("total_usd_balance").sum().alias("cum_usd_balance")
# )
# token_per_balance_df = (
#     dist_df.join(cumu_bal_sum_df, on="wallet_address", how="left")
#     .cast({"total_hwave": pl.Float64})
#     .with_columns(
#         (pl.col("total_hwave") / pl.col("cum_usd_balance")).alias(
#             "tokens_per_usd_balance"
#         )
#     )
#     .with_columns(
#         (
#             pl.col("tokens_per_usd_balance") * pl.lit(TOKEN_PRICE_FDV_LOW) * pl.lit(365)
#         ).alias("apr_per_usd_balance_low"),
#         (
#             pl.col("tokens_per_usd_balance")
#             * pl.lit(TOKEN_PRICE_FDV_HIGH)
#             * pl.lit(365)
#         ).alias("apr_per_usd_balance_high"),
#     )
# )
# # ).select(
# #     "wallet_address",
# #     "total_distributed",
# #     "cum_usd_balance",
# #     "tokens_per_usd_balance"
# # ).sort(pl.col("tokens_per_usd_balance").desc())
# logger.info(
#     f"token_per_balance_df: {token_per_balance_df.filter(pl.col('wallet_address') == TEST_WALLET)}"
# )

# daily_tokens_df = (
#     daily_usd_df.join(
#         token_per_balance_df.select(["wallet_address", "tokens_per_usd_balance"]),
#         on="wallet_address",
#         how="left",
#     )
#     .with_columns(
#         (pl.col("total_usd_balance") * pl.col("tokens_per_usd_balance")).alias(
#             "daily_tokens"
#         ),
#         (
#             (pl.col("total_usd_balance") * pl.col("tokens_per_usd_balance"))
#             .cum_sum()
#             .over("wallet_address", order_by="date")
#         ).alias("cumu_tokens"),
#     )
#     .with_columns(
#         (
#             pl.col("daily_tokens")
#             * pl.lit(TOKEN_PRICE_FDV_LOW)
#             * pl.lit(365)
#             / pl.col("total_usd_balance")
#         ).alias("apr_estimate_low"),
#         (
#             pl.col("daily_tokens")
#             * pl.lit(TOKEN_PRICE_FDV_HIGH)
#             * pl.lit(365)
#             / pl.col("total_usd_balance")
#         ).alias("apr_estimate_high"),
#     )
# )

# plot_user(daily_tokens_df, TEST_WALLET)
# plot_dist(token_per_balance_df)

# # test_df = daily_usd_df.filter(pl.col("wallet_address") == TEST_WALLET)

# # logger.info(f"hist_df: {hist_df.head(10)}")
