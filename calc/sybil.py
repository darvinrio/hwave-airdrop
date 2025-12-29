from loguru import logger
import polars as pl

from hyperlend_config import FLAG_SYBIL
from utils.checksum import safe_checksum_address


def get_sybil_df_lazy() -> pl.LazyFrame:
    """
    Load and concatenate sybil data from multiple sources.
    Returns:
    pl.DataFrame
        A DataFrame containing sybil data with columns:
        - wallet_address
        - reason
    """
    sybil_df: pl.LazyFrame = (
        pl.concat(
            [
                pl.scan_csv("sources/csv/sybil/dune_eth.csv"),
                pl.scan_csv("sources/csv/sybil/bubble_eth.csv"),
                pl.scan_csv("sources/csv/sybil/dune_hyperevm.csv"),
                pl.scan_csv("sources/csv/sybil/sentio_hyperevm.csv"),
                # pl.scan_csv("analysis/known_sybil/random.csv")
            ]
        )
        .unique(subset=["wallet_address"])
        .with_columns(
            pl.col("wallet_address").map_elements(
                safe_checksum_address, return_dtype=pl.String
            )
        )
    )
    return sybil_df


def get_sybil_df() -> pl.DataFrame:
    """
    Load and concatenate sybil data from multiple sources.
    Returns:
    pl.DataFrame
        A DataFrame containing sybil data with columns:
        - wallet_address
        - reason
    """
    sybil_df: pl.DataFrame = get_sybil_df_lazy().collect()
    return sybil_df


def label_sybil_addresses(latest_df: pl.DataFrame) -> pl.DataFrame:
    """
    Label sybil addresses in the latest DataFrame.
    Parameters:
    latest_df (pl.DataFrame): The latest DataFrame containing wallet addresses.
    Returns:
    pl.DataFrame
        The updated DataFrame with sybil addresses labeled.
    """
    sybil_df = get_sybil_df().rename({"wallet_address": "sybil_address"})
    if (not sybil_df.is_empty()) and FLAG_SYBIL:
        latest_df = latest_df.join(
            sybil_df,
            left_on="wallet_address",
            right_on="sybil_address",
            how="left",
        ).rename({"reason": "sybil_reason"})
    else:
        latest_df = latest_df.with_columns(
            pl.lit(None).cast(pl.Utf8).alias("sybil_reason")
        )

    return latest_df.with_columns(
        pl.when(pl.col("sybil_reason").is_not_null())
        .then(True)
        .otherwise(False)
        .alias("is_sybil")
    )


def label_sybil_addresses_lazy(latest_df: pl.LazyFrame) -> pl.LazyFrame:
    """
    Label sybil addresses in the latest DataFrame.
    Parameters:
    latest_df (pl.DataFrame): The latest DataFrame containing wallet addresses.
    Returns:
    pl.DataFrame
        The updated DataFrame with sybil addresses labeled.
    """
    sybil_df = get_sybil_df_lazy().rename({"wallet_address": "sybil_address"})
    if FLAG_SYBIL:
        latest_df = latest_df.join(
            sybil_df,
            left_on="wallet_address",
            right_on="sybil_address",
            how="left",
        ).rename({"reason": "sybil_reason"})
    else:
        latest_df = latest_df.with_columns(
            pl.lit(None).cast(pl.Utf8).alias("sybil_reason")
        )

    return latest_df.with_columns(
        pl.when(pl.col("sybil_reason").is_not_null())
        .then(True)
        .otherwise(False)
        .alias("is_sybil")
    )
