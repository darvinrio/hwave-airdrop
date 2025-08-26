from typing import Dict
import polars as pl
from loguru import logger
from pathlib import Path

from cache.proxy import get_account_endpoint_data
from calc.destruct import destruct_points
from config import CACHE_DIR, REFRESH


def load_labelled_contracts():
    """
    Load and process labelled contract data from CSV files, filter for contracts, and save the results to CSV files.
    Returns a DataFrame containing all detected contracts sorted by defi_wave in descending order.
    """
    hwhype_df = get_account_endpoint_data(
        "hwhype_999", refresh=REFRESH, cache_dir=CACHE_DIR
    )
    hwhlp_df = get_account_endpoint_data(
        "hwhlp_999", refresh=REFRESH, cache_dir=CACHE_DIR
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


if __name__ == "__main__":
    contract_df = load_labelled_contracts()
    contract_df = contract_df.filter(
        # filter eip7702 proxy type
        pl.col("proxy_type") != "eip7702",
        # filter gnosis safe proxy
        pl.col("name") != "GnosisSafeProxy",
        # filter safe proxy
        pl.col("name") != "SafeProxy",
        # filter zero defi wave
        pl.col("defi_wave") > 0,
        
        # hyperbrick liquidity book token
        (pl.col("name") != "Liquidity Book Token")
    )

    blacklist_df = pl.read_csv("sources/csv/blacklist.csv")
    manual_filter_df = pl.read_csv(
        "tests/intergrations_detect/sources/manual_labelled.csv"
    )

    post_blacklist_df = contract_df.join(
        blacklist_df, on="wallet_address", how="left"
    ).with_columns(pl.col("reason").is_null().alias("not_blacklisted"))

    post_filter_df = post_blacklist_df.filter(pl.col("not_blacklisted") == True).drop(
        "not_blacklisted", "reason"
    )
    post_filter_df = post_filter_df.join(
        manual_filter_df, on="wallet_address", how="anti")
    post_filter_df.write_csv("tests/intergrations_detect/output/pending_contracts.csv")
