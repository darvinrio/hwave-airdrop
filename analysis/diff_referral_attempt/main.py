import polars as pl
import altair as alt
from loguru import logger
import json

from analysis.diff_referral_attempt.plot import plot_top100


airdrop_amount = 0.01 * 1e9

latest_df = pl.read_csv("output/3_destructed.csv")
referral_df = pl.read_csv("output/2_referral_map.csv")

concat_df = latest_df.join(
    referral_df, how="left", left_on="wallet_address", right_on="referred_address"
).select(pl.all().exclude("points"))

total_referred_points_df = (
    concat_df.drop_nulls(subset=["referrer_address"])
    .group_by(["referrer_address", "referral_code"])
    .agg(
        pl.col("bonus_eligible_defi_wave").sum().alias("total_referred_wave"),
        (
            pl.col("yt_defi_wave")
            * pl.col("bonus_eligible_defi_wave")
            / pl.col("defi_wave")
        )
        .sum()
        .alias("total_referred_yt_wave"),
        pl.col("wallet_address").count().alias("total_referred_count"),
    )
    .rename(
        {
            "referral_code": "own_referral_code",
            "referrer_address": "wallet_address",
        }
    )
    .with_columns(
        pl.col("total_referred_wave")
        .rank("dense", descending=True)
        .alias("referral_rank"),
        
        (pl.col("total_referred_yt_wave") / pl.col("total_referred_wave")).alias(
            "yt_ratio"
        )
    )
)

top100_df = total_referred_points_df.filter(
    pl.col("referral_rank") <= 100,
).with_columns(
    pl.col()
)

top100_df.sort("referral_rank").write_csv("t.csv")


plot_top100(top100_df)