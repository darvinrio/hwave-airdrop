from typing import Dict
from typing import List
from hyperlend_config import OUTPUT_DIR
import polars as pl
from loguru import logger


def get_blacklist_data() -> pl.DataFrame:
    """
    Fetches the blacklist data from a CSV file.
    """
    try:
        blacklist_df = pl.read_csv("sources/csv/blacklist.csv")
        team_wallets_df = pl.read_csv("sources/csv/team_wallets.csv").select(
            "wallet_address", "reason"
        )
        filter_list = pl.concat([blacklist_df, team_wallets_df]).unique()
        logger.info("Blacklist data fetched successfully.")
        return filter_list
    except Exception as e:
        logger.error(f"Failed to fetch blacklist data: {e}")
        return pl.DataFrame()


def filter_blacklisted_addresses(df: pl.DataFrame) -> pl.DataFrame:
    """
    Filters out blacklisted wallet addresses from the given DataFrame.
    """
    blacklist_df = get_blacklist_data()
    if blacklist_df.is_empty():
        logger.warning("No blacklist data available. Returning original DataFrame.")
        return df

    # Filter out blacklisted addresses
    filtered_df = df.filter(
        ~pl.col("wallet_address").is_in(blacklist_df["wallet_address"])
    )
    logger.info(f"Filtered out {df.height - filtered_df.height} blacklisted addresses.")

    # export filtered out DataFrame
    filtered_out_df = df.filter(
        pl.col("wallet_address").is_in(blacklist_df["wallet_address"])
    )
    with_info = blacklist_df.join(filtered_out_df, on="wallet_address", how="right")
    with_info.write_csv("output/1b_filtered_data.csv")

    return filtered_df


def filter_blacklisted_addresses_lazy(df: pl.LazyFrame) -> pl.LazyFrame:
    """
    Filters out blacklisted wallet addresses from the given DataFrame.
    """
    blacklist_df = get_blacklist_data()
    if blacklist_df.is_empty():
        logger.warning("No blacklist data available. Returning original DataFrame.")
        return df

    # Filter out blacklisted addresses
    filtered_df = df.filter(
        ~pl.col("wallet_address").is_in(blacklist_df["wallet_address"].implode())
    )
    logger.info(
        f"Filtered out {df.collect().height - filtered_df.collect().height} blacklisted addresses."
    )

    # export filtered out DataFrame
    filtered_out_df = df.filter(
        pl.col("wallet_address").is_in(blacklist_df["wallet_address"].implode())
    )
    with_info = blacklist_df.join(
        filtered_out_df.collect(), on="wallet_address", how="right"
    )
    with_info.write_csv(f"{OUTPUT_DIR}/2b_filtered_data.csv")

    return filtered_df


def filter_zero_point_protocols(
    df: pl.LazyFrame, points_to_check: List[str] = ["hwhype_invariant"]
) -> pl.LazyFrame:
    """
    Filters out zero point protocols from the given DataFrame.
    """

    protocols = df.select("protocol_id").unique().collect().to_series()
    protocols = protocols.filter(protocols.str.contains("pendlept")).to_list()
    filtered_df = df.filter(~pl.col("protocol_id").is_in(protocols))

    # check if filtered points are summing to 0
    failed_checks: List[Dict[str, str | float]] = []
    for point in points_to_check:
        point_sum = (
            df.filter(pl.col("protocol_id").is_in(protocols))
            .select(point)
            .sum()
            .collect()
            .item()
        )
        if point_sum != 0:
            failed_checks.append({"point": point, "sum": point_sum})
            logger.warning(
                f"Filtered points are not summing to 0 for {point}. Sum: {point_sum}"
            )

    if failed_checks:
        logger.error(f"Filtered points are not summing to 0 for {failed_checks}.")
        raise ValueError("Filtered points are not summing to 0.")
    else:
        logger.info("Filtered points are summing to 0.")

    logger.info(
        f"Filtered out {df.collect().height - filtered_df.collect().height} zero point protocol entries."
    )
    return filtered_df
