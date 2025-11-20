import polars as pl
from loguru import logger

from s2_config  import DECIMAL_PRECISION

POINT_CLIPPING = 40e6
REFFERAL_COUNT_CLIPPING = 20

old_min, old_max = 1 / REFFERAL_COUNT_CLIPPING, 1.0
NEW_MIN, NEW_MAX = 0.5, 1.0


def calculate_top100_points(df_with_referrals: pl.DataFrame) -> pl.DataFrame:
    """
    Calculate top 100 points based on the latest_df.
    """
    # df_with_referrals =
    df_with_referrals = (
        df_with_referrals.select(
            [
                "wallet_address",
                "is_sybil",
                "own_referral_code",
                "total_referred_wave",
                "total_referred_count",
                "referral_rank",
            ]
        )
        .filter(
            pl.col("total_referred_count") > 2,
            pl.col("is_sybil") == False,
        )
        .with_columns(
            pl.col("total_referred_wave")
            .rank("dense", descending=True)
            .alias("referral_rank"),
        )
    )
    # logger.info(df_with_referrals.head())
    df_with_referrals.write_csv("output/8a_referral_ranking.csv")

    top100_df = df_with_referrals.filter(pl.col("referral_rank") <= 100).select(
        [
            "wallet_address",
            "is_sybil",
            "own_referral_code",
            "total_referred_wave",
            "total_referred_count",
            "referral_rank",
        ]
    )

    top100_df = (
        top100_df.with_columns(
            # scaling for referral count
            (
                (
                    pl.col("total_referred_count").clip(
                        upper_bound=REFFERAL_COUNT_CLIPPING
                    )
                )
                / (pl.lit(REFFERAL_COUNT_CLIPPING))
            ).alias("total_referred_scaling"),
        )
        # converting scaling
        .with_columns(
            (
                NEW_MIN
                + (pl.col("total_referred_scaling") - old_min)
                * (NEW_MAX - NEW_MIN)
                / (old_max - old_min)
            ).alias("total_referred_scaling")
        )
        .with_columns(
            # scale the total_referred_wave_clipped by the referral count scaling
            (pl.col("total_referred_wave") * pl.col("total_referred_scaling"))
            .cast(pl.Decimal(None, DECIMAL_PRECISION))
            .alias("total_referred_wave_scaled"),
        )
        .with_columns(
            # clip at 40M points (2x mean)
            pl.col("total_referred_wave_scaled")
            .clip(upper_bound=POINT_CLIPPING)
            .alias("total_referred_wave_scaled_clipped")
        )
        .rename({"total_referred_wave_scaled_clipped": "top100_referral_bonus_wave"})
    )

    top100_df = top100_df.with_columns(
        pl.when(
            pl.col("wallet_address") == "0x0ACFdcF97909503C844e0AE437EdD0fF9AF6cFff"
        )
        .then(
            pl.col("top100_referral_bonus_wave")
            - pl.lit(1e-6).cast(pl.Decimal(None, DECIMAL_PRECISION))
        )
        .otherwise(pl.col("top100_referral_bonus_wave"))
        .alias("top100_referral_bonus_wave")
    )

    # top100_df.write_csv("top100_referral_bonus.csv")
    top100_df.write_csv("output/8b_referral_bonus.csv")

    return top100_df.select(
        ["wallet_address", "referral_rank", "top100_referral_bonus_wave"]
    )
