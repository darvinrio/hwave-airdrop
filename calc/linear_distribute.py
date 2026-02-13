from decimal import Decimal, getcontext

import polars as pl
from loguru import logger
from s2_config import DECIMAL_PRECISION

from utils.millify import fmt_number

# Set precision high enough to handle large numbers
getcontext().prec = 50


def linear_distribute_token(
    df: pl.DataFrame,
    col: str,
    token_amount: float,
    token_name: str,
    token_decimals: int = 18,
    distributed_wei_column: str | None = None,
) -> pl.DataFrame:
    """
    Distribute tokens to users based on their proportional share in a DataFrame column.

    The function performs a two-level distribution:
    1. Initial distribution based on proportional shares
    2. If there are remaining tokens due to rounding, distributes them to top addresses

    Parameters:
    df (pl.DataFrame): Polars DataFrame containing user data
    col (str): Name of the column containing user points/shares
    token_amount (float): Total amount of tokens to distribute
    token_name (str): Name of the token being distributed
    token_decimals (int, optional): Number of decimal places for the token. Defaults to 18.

    Returns:
    pl.DataFrame: Updated DataFrame with new column '{distributed_token_name_wei}' containing
                 distributed amounts in wei
    Notes:
        - Uses decimal arithmetic to handle precise token amounts
        - Rounds down initial distribution to avoid overallocation
        - Remaining wei are distributed to top addresses one by one
        - All amounts are calculated and stored in wei (smallest token unit)
    """

    decimal_adj = Decimal(f"1e{token_decimals}")
    token_amount_wei = Decimal(token_amount) * decimal_adj
    if distributed_wei_column is None:
        distributed_wei_column = f"distributed_{token_name.lower()}_wei"
    logger.info(
        f"Distributing {token_amount}({fmt_number(token_amount)}) {token_name} ({token_amount_wei} wei)"
    )
    logger.debug("#" * 100)

    df = df.with_columns(pl.col(col).cast(pl.Decimal(None, DECIMAL_PRECISION))).sort(
        col, descending=True
    )
    points = df[col].to_list()
    points_decimal = [Decimal(str(point)) for point in points]

    # Calculate total points
    total_points_decimal = sum(points_decimal)
    logger.debug(f"Total points in column '{col}': {total_points_decimal}")

    # Level 1 distribution: calculate proportional shares rounded down
    ratio = token_amount_wei / total_points_decimal
    amts_wei = [str(int(point * ratio)) for point in points_decimal]
    df = df.with_columns(pl.Series(distributed_wei_column, amts_wei))
    logger.debug(df.head(10))

    # Calculate sum of distributed tokens
    sum_distributed_wei = sum(Decimal(x) for x in df[distributed_wei_column].to_list())

    logger.debug("Level 1 distribution done")
    logger.debug(f"Total {token_name} distributed in wei: {sum_distributed_wei}")

    if sum_distributed_wei == token_amount_wei:
        logger.debug("Level 1 distribution successful")
        logger.success(
            f"Total {token_name} distributed in {token_decimals} decimals: {sum_distributed_wei / decimal_adj} in One run"
        )
        return df
    else:
        logger.debug("Level 1 distribution failed")
        logger.debug(f"Difference WEI: {token_amount_wei - sum_distributed_wei}")
        logger.debug(
            f"Difference: {(token_amount_wei - sum_distributed_wei) / decimal_adj}"
        )

        # Level 2 distribution
        excess_wei = token_amount_wei - sum_distributed_wei
        if excess_wei < 0:
            raise ValueError("Excess wei is negative. Check your calculations.")
        amts_wei = df[distributed_wei_column].to_list()
        # Add 1 wei to the top addresses (those with row_num < excess_int)
        new_amts_wei = [
            str(Decimal(x) + Decimal(1)) if i < excess_wei else x
            for i, x in enumerate(amts_wei)
        ]
        df = df.with_columns(pl.Series(distributed_wei_column, new_amts_wei))

        # Final verification
        sum_distributed_wei = sum(
            Decimal(x) for x in df[distributed_wei_column].to_list()
        )
        diff_wei = token_amount_wei - sum_distributed_wei

        logger.debug(
            f"After redistribution, TOTAL {token_name} WEI DISTRIBUTED: {sum_distributed_wei} ({sum_distributed_wei / decimal_adj})"
        )
        logger.debug(
            f"Difference after redistribution WEI: {diff_wei} ({(diff_wei) / decimal_adj})"
        )
        if sum_distributed_wei != token_amount_wei:
            logger.error(f"Final distribution mismatch: Diff {diff_wei}")
            logger.error(
                f"{sum_distributed_wei} wei distributed, expected {token_amount_wei} wei ()"
            )
        else:
            logger.success(
                f"Total {token_name} distributed in {token_decimals} decimals: {sum_distributed_wei / decimal_adj} in Two runs"
            )

        return df


if __name__ == "__main__":
    logger.warning("This module is not intended to be run directly.")
    logger.warning("Please import it in your main application.")

    df_with_referrals = pl.read_csv("output/4_df_with_referrals.csv")
    top100_df = df_with_referrals.filter(pl.col("referral_rank") <= 100).select(
        [
            "wallet_address",
            "own_referral_code",
            "total_referred_wave",
            "total_referred_count",
            "referral_rank",
        ]
    )
    distributed_df = linear_distribute_token(
        top100_df, "total_referred_wave", 1_000_000, "Lord", token_decimals=18
    )
    logger.info(distributed_df.head(10))
    logger.info(distributed_df.shape)
    distributed_df.write_csv("calc/top100_distributed.csv")


# ┌─────────────────────────────────┬───────────────────┬─────────────────────┬──────────────────────┬───────────────┬──────────────────────────┐
# │ wallet_address                  ┆ own_referral_code ┆ total_referred_wave ┆ total_referred_count ┆ referral_rank ┆ distributed_lord_wei     │
# │ ---                             ┆ ---               ┆ ---                 ┆ ---                  ┆ ---           ┆ ---                      │
# │ str                             ┆ str               ┆ f64                 ┆ i64                  ┆ i64           ┆ str                      │
# ╞═════════════════════════════════╪═══════════════════╪═════════════════════╪══════════════════════╪═══════════════╪══════════════════════════╡
# │ 0x9c919bd5222dA7E44AD276D3E98a… ┆ CODE11            ┆ 2.7133e8            ┆ 14                   ┆ 1             ┆ 171849037622280494087535 │
# │ 0x17FC9786B2f98de35F5447CE70D4… ┆ MAJOR             ┆ 2.2197e8            ┆ 24                   ┆ 2             ┆ 140586953399859136047536 │
# │ 0x75Fe1A3096AeD9164161022Ed256… ┆ ILHYUN            ┆ 2.0817e8            ┆ 179                  ┆ 3             ┆ 131849744115280625467163 │
# │ 0x36B5a505C528159E6b70bBaB08C6… ┆ OTT1              ┆ 9.2672e7            ┆ 24                   ┆ 4             ┆ 58695372074053351399183  │
# │ 0xc05A688B323bd483f79b0DBDF94d… ┆ HYPERWAVE1        ┆ 4.2423e7            ┆ 2                    ┆ 5             ┆ 26869013053967846615599  │
# │ 0xAd90f2350466104180049d297071… ┆ HYPERLIQUIDINDO   ┆ 3.8392e7            ┆ 61                   ┆ 6             ┆ 24315892429392395853839  │
# │ 0x93b05fa4DBf106F90Dc6D1c7d6A3… ┆ STRONGD           ┆ 3.4854e7            ┆ 1                    ┆ 7             ┆ 22075484219834381204858  │
# │ 0x23671117dbbc647C65177565DAAb… ┆ HYPERTIGER        ┆ 3.4030e7            ┆ 1                    ┆ 8             ┆ 21553579073225850713129  │
# │ 0xe1e912081323EC77bC730993fFe6… ┆ PHEN              ┆ 3.3254e7            ┆ 3                    ┆ 9             ┆ 21062092336471218199764  │
# │ 0xf08214cbe3527cf4FD65bfcE128e… ┆ GI0LD             ┆ 2.8552e7            ┆ 1                    ┆ 10            ┆ 18083975570023529832155  │
# └─────────────────────────────────┴───────────────────┴─────────────────────┴──────────────────────┴───────────────┴──────────────────────────
