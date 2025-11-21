import polars as pl
from loguru import logger
from calc.sybil import label_sybil_addresses

from s2_config import DECIMAL_PRECISION


def calculate_referral_data(
    latest_df: pl.DataFrame, referral_df: pl.DataFrame
) -> pl.DataFrame:

    # logger.debug("Latest DataFrame:")
    # logger.debug(latest_df.head())
    # logger.debug("Referral DataFrame:")
    # logger.debug(referral_df.head())

    # join referral info
    concat_df = latest_df.join(
        referral_df, how="left", left_on="wallet_address", right_on="referred_address"
    ).select(pl.all().exclude("points"))

    # logger.info("Concatenated referral data with latest DataFrame.")
    # logger.debug(concat_df.head())

    # find total points per referred_address
    total_referred_points_df = (
        concat_df.drop_nulls(subset=["referrer_address"])
        .group_by(["referrer_address", "referral_code"])
        .agg(
            pl.col("bonus_eligible_defi_wave").sum().alias("total_referred_wave"),
            pl.col("yt_defi_wave").sum().alias("total_referred_yt_wave"),
            (
                pl.when(pl.col("bonus_eligible_defi_wave") > 0)
                .then(pl.col("wallet_address"))
                .otherwise(None)
            )
            .count()
            .alias("total_referred_count"),
        )
        .rename(
            {
                "referral_code": "own_referral_code",
                "referrer_address": "wallet_address",
            }
        )
    )

    # label sybil addresses in the referrer list
    total_referred_points_df = label_sybil_addresses(total_referred_points_df)

    # logger.info("Calculated total points per referred address.")
    # logger.debug(total_referred_points_df.head())

    # join total points back to the main DataFrame
    with_ref_df = (
        concat_df.join(
            total_referred_points_df, how="full", on="wallet_address", coalesce=True
        )
        .with_columns(
            # pl.col("wallet_address").fill_null(pl.col("referrer_address_right")).alias("wallet_address"),
            pl.col("total_referred_wave").fill_null(0.0).alias("total_referred_wave"),
            # fill nulls of following columns
            # is_sybil,yt_defi_wave,defi_wave,bonus_eligible_defi_wave
            pl.col("is_sybil")
            .fill_null(pl.col("is_sybil_right"))
            .fill_null(False)
            .alias("is_sybil"),
            pl.col("sybil_reason")
            .fill_null(pl.col("sybil_reason_right"))
            .fill_null(False)
            .alias("sybil_reason"),
            pl.col("yt_defi_wave").fill_null(0.0).alias("yt_defi_wave"),
            pl.col("defi_wave").fill_null(0.0).alias("defi_wave"),
            pl.col("bonus_eligible_defi_wave")
            .fill_null(0.0)
            .alias("bonus_eligible_defi_wave"),
        )
        .drop("is_sybil_right", "sybil_reason_right")
    )

    print(
        with_ref_df.filter(
            pl.col("wallet_address") == "0x087327f3ea31EDCF6e1Bb53b4be70Ef41db2ddA6"
        )
    )

    # calc referral bonus, referral code bonus, referral rank
    # 5% of total referred wave
    # 5% boost on own points if referral code is used
    # 5% boost on mr_block community (since they technically used a referral code)
    mrblock_df = pl.read_csv("sources/csv/multiplier_sources/mrblock.csv")
    mrblock_list = mrblock_df.select("wallet_address").to_series().to_list()
    with_ref_df = (
        with_ref_df.with_columns(
            pl.when(pl.col("wallet_address").is_in(mrblock_list))
            .then(pl.lit("MRBLOCK"))
            .otherwise(pl.col("referral_code"))
            .alias("referral_code")
        )
        .with_columns(
            (pl.col("total_referred_wave") * 0.05 * (~pl.col("is_sybil")).cast(pl.Int8))
            .cast(pl.Decimal(None, DECIMAL_PRECISION))
            .alias("referral_bonus_wave"),
            (
                pl.col("referral_code")
                .is_not_null()
                .cast(pl.Int8)
                .cast(pl.Decimal(None, 0))
                * (pl.col("bonus_eligible_defi_wave"))
                * 0.05
            )
            .cast(pl.Decimal(None, DECIMAL_PRECISION))
            .alias("referral_code_bonus_wave"),
        )
        .with_columns(
            pl.col("referral_bonus_wave")
            .rank("dense", descending=True)
            .alias("referral_rank"),
        )
        .sort("referral_rank")
    )

    return with_ref_df
