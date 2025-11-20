import polars as pl
from loguru import logger

from cache.proxy import get_jigsaw_mapping_data
from s2_config  import REFRESH


def resolve_jigsaw_mapping(df: pl.DataFrame) -> pl.DataFrame:
    """
    Replaces wallet addresses with their corresponding Jigsaw mappings if available.
    Args:
        df (pl.DataFrame): Input DataFrame containing a 'wallet_address' column.
    Returns:
        pl.DataFrame: DataFrame with 'wallet_address' replaced by Jigsaw mappings where applicable.
    """
    jigsaw_mapping_df = get_jigsaw_mapping_data(refresh=REFRESH)
    if jigsaw_mapping_df is None or jigsaw_mapping_df.is_empty():
        logger.warning(
            "Jigsaw mapping data is empty or not available. Returning original DataFrame."
        )
        return df

    mapping = dict(
        zip(
            jigsaw_mapping_df["holding_address"].to_list(),
            jigsaw_mapping_df["wallet_address"].to_list(),
        )
    )

    jigsaw_holding_df = df.filter(pl.col("wallet_address").is_in(mapping.keys()))
    if jigsaw_holding_df.is_empty():
        logger.info(
            "No wallet addresses found in Jigsaw mapping. Returning original DataFrame."
        )
        return df
    replaced_wallets = jigsaw_holding_df.select("wallet_address").n_unique()
    logger.info(
        f"Replacing {replaced_wallets} wallet addresses and {jigsaw_holding_df.height} entries using Jigsaw mapping."
    )
    jigsaw_holding_df.write_csv("output/1d_jigsaw_holding_addresses_entries.csv")

    return df.with_columns(
        pl.col("wallet_address").replace(mapping).alias("wallet_address")
    )
