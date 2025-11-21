from typing import Dict, Tuple
import polars as pl
from loguru import logger

from cache.proxy import get_account_endpoint_data
from calc.destruct import destruct_points
from s2_config  import CACHE_DIR, REFRESH
from tests.intergrations_detect.blockscout.prep import (
    fetch_addresses_info,
    prep_label_df,
)

i = 0


def load_labelled() -> Tuple[pl.DataFrame, pl.DataFrame]:
    global i
    hwhype_df = get_account_endpoint_data(
        "hwhype_999", refresh=REFRESH, cache_dir=CACHE_DIR
    )
    hwhlp_df = get_account_endpoint_data(
        "hwhlp_999", refresh=REFRESH, cache_dir=CACHE_DIR
    )
    hwusd_df = get_account_endpoint_data(
        "hwusd_999", refresh=REFRESH, cache_dir=CACHE_DIR
    )
    # concatenate the two dataframes and add a base_asset column
    hwhlp_df = hwhlp_df.with_columns(pl.lit("hwhlp").alias("base_asset"))
    hwhype_df = hwhype_df.with_columns(pl.lit("hwhype").alias("base_asset"))
    df = pl.concat([hwhype_df, hwhlp_df], how="vertical")

    destructed_df = destruct_points(df)
    eth_label_df = pl.read_csv(
        "tests/intergrations_detect/sources/prep_ethereum_address_info.csv"
    )
    hy_label_df = pl.read_csv(
        "tests/intergrations_detect/sources/prep_hyperevm_address_info.csv"
    )

    eth_labelled_df = destructed_df.join(eth_label_df, on="wallet_address", how="left")
    hy_labelled_df = destructed_df.join(hy_label_df, on="wallet_address", how="left")

    missing_eth = eth_labelled_df.filter(pl.col("is_contract").is_null()).with_columns(
        pl.lit("ethereum").alias("chain")
    )
    missing_hy = hy_labelled_df.filter(pl.col("is_contract").is_null()).with_columns(
        pl.lit("hyperevm").alias("chain")
    )
    missing_df = pl.concat([missing_eth, missing_hy], how="vertical")
    missing_df.write_csv("tests/intergrations_detect/output/missing_labelled.csv")

    if missing_df.is_empty():
        logger.info("No missing labelled data")
        return eth_labelled_df, hy_labelled_df
    else:
        append_missing(missing_df)
        i += 1
        if i > 1:
            raise ValueError("Too many iterations, something is wrong")
        # reload after appending
        return load_labelled()


def append_missing(missing_df):

    hyperevm_address_info = fetch_addresses_info(
        missing_df, "wallet_address", "hyperevm"
    )
    ethereum_address_info = fetch_addresses_info(
        missing_df, "wallet_address", "ethereum"
    )

    hy_append_df = prep_label_df(hyperevm_address_info)
    eth_append_df = prep_label_df(ethereum_address_info)

    # load existing
    hy_df = pl.read_csv(
        "tests/intergrations_detect/sources/prep_hyperevm_address_info.csv"
    )
    eth_df = pl.read_csv(
        "tests/intergrations_detect/sources/prep_ethereum_address_info.csv"
    )

    final_hy_df = (
        pl.concat([hy_df, hy_append_df], how="vertical")
        .unique(subset=["wallet_address"])
        .sort("wallet_address")
    )
    final_eth_df = (
        pl.concat([eth_df, eth_append_df], how="vertical")
        .unique(subset=["wallet_address"])
        .sort("wallet_address")
    )

    final_hy_df.write_csv(
        "tests/intergrations_detect/sources/prep_hyperevm_address_info.csv"
    )
    final_eth_df.write_csv(
        "tests/intergrations_detect/sources/prep_ethereum_address_info.csv"
    )


def load_labelled_contracts():
    """
    Load and process labelled contract data from CSV files, filter for contracts, and save the results to CSV files.
    Returns a DataFrame containing all detected contracts sorted by defi_wave in descending order.
    """
    eth_labelled_df, hy_labelled_df = load_labelled()

    eth_contract_df = (
        eth_labelled_df.filter(pl.col("is_contract") == True)
        .sort("defi_wave", descending=True)
        .with_columns(pl.lit("ethereum").alias("chain"))
    )
    # eth_contract_df.write_csv("tests/intergrations_detect/output/detected_eth_contracts.csv")
    logger.info(f"eth_contract_df: {eth_contract_df.shape}")
    # logger.info(f"eth_contract_df: {eth_contract_df.head(3)}")

    hy_contract_df = (
        hy_labelled_df.filter(pl.col("is_contract") == True)
        .sort("defi_wave", descending=True)
        .with_columns(pl.lit("hyperevm").alias("chain"))
    )
    # hy_contract_df.write_csv("tests/intergrations_detect/output/detected_hy_contracts.csv")
    logger.info(f"hy_contract_df: {hy_contract_df.shape}")
    # logger.info(f"hy_contract_df: {hy_contract_df.head(3)}")

    contract_df = pl.concat([eth_contract_df, hy_contract_df], how="vertical").sort(
        "defi_wave", descending=True
    )
    contract_df.write_csv(
        "tests/intergrations_detect/output/detected_all_contracts.csv"
    )

    return contract_df
