from decimal import Decimal, getcontext
from loguru import logger
import polars as pl

from utils.millify import fmt_number

# Set precision high enough to handle large numbers
getcontext().prec = 50


def linear_distribute_token(
    df: pl.DataFrame,
    col: str,
    token_amount: float,
    token_name: str,
    token_decimals: int = 18,
    distributed_wei_column: str = None,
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
    logger.info(f"Distributing {token_amount}({fmt_number(token_amount)}) {token_name} ({token_amount_wei} wei)")
    logger.debug("#" * 100)

    df = df.with_columns(pl.col(col).cast(pl.Decimal()).alias(f"{col}_decimal"))

    # Calculate total points
    total_points_decimal = df.select(pl.col(f"{col}_decimal").sum()).item()
    logger.debug(f"Total points in column '{col}': {total_points_decimal}")

    # Level 1 distribution: calculate proportional shares rounded down
    df = df.with_columns(
        (
            pl.col(f"{col}_decimal")
            * pl.lit(token_amount_wei)
            / pl.lit(total_points_decimal)
        ).alias(distributed_wei_column)
    )

    def quantize(x: Decimal) -> Decimal:
        return x.quantize(Decimal("1"), rounding="ROUND_DOWN")

    df = df.with_columns(
        pl.col(distributed_wei_column)
        .map_elements(lambda x: quantize(x), return_dtype=pl.Decimal())
        .alias(distributed_wei_column)
    )
    logger.debug(df.head(10))

    # Sort by distributed amount (descending)
    df = df.sort(distributed_wei_column, descending=True)

    # Calculate sum of distributed tokens
    sum_distributed_wei = df.select(pl.col(distributed_wei_column).sum()).item()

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

        excess_int = int(excess_wei)

        # Create a row number column to identify top addresses
        df = df.with_row_index("row_num")

        # Add 1 wei to the top addresses (those with row_num < excess_int)
        df = df.with_columns(
            pl.when(pl.col("row_num") < excess_int)
            .then(pl.col(distributed_wei_column) + 1)
            .otherwise(pl.col(distributed_wei_column))
            .alias(distributed_wei_column)
        )

        # Remove the temporary row number column
        df = df.drop("row_num")

        # Final verification
        sum_distributed_wei = Decimal(
            str(df.select(pl.col(distributed_wei_column).sum()).item())
        )
        diff_wei = token_amount_wei - sum_distributed_wei 

        logger.debug(
            f"After redistribution, TOTAL {token_name} WEI DISTRIBUTED: {sum_distributed_wei} ({sum_distributed_wei / decimal_adj})"
        )
        logger.debug(
            f"Difference after redistribution WEI: {diff_wei} ({(diff_wei) / decimal_adj})"
        )
        if sum_distributed_wei != token_amount_wei:
            logger.error(
                f"Final distribution mismatch: Diff {diff_wei}"
            )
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
