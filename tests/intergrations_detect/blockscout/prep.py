from typing import Dict
import polars as pl
from loguru import logger
import json
from pathlib import Path

from cache.proxy import get_account_endpoint_data
from s2_config  import CACHE_DIR, REFRESH
from tests.intergrations_detect.blockscout.utils.address_info import (
    get_blockscout_endpoint_address_info,
)
from tests.intergrations_detect.blockscout.helpers.constants import info_dict

REFRESH_TOKENS_HOLDERS = False


def get_hyper_address_info(address: str, chain: str):
    """
    Check cache for address info, if not found, call endpoint and cache result.
    """
    info = info_dict.get(chain)
    cache_dir = Path(f"cache/{info['folder']}")
    cache_file = cache_dir / f"{address}.json"
    if cache_file.exists():
        try:
            with open(cache_file, "r") as f:
                data = json.load(f)
            logger.info(f"Loaded cached address info for {address}")
            return data
        except json.JSONDecodeError as e:
            logger.warning(
                f"Invalid cache file for {address}, fetching fresh data: {e}"
            )
    # If not cached or cache is invalid, call endpoint
    return get_blockscout_endpoint_address_info(address, info["url"], info["folder"])


def fetch_addresses_info(df: pl.DataFrame, col: str, chain: str):
    """
    Fetch address info for all unique addresses in the specified column of a DataFrame.

    Args:
        df: Polars DataFrame containing address data
        col: Column name containing wallet addresses

    Returns:
        Dict mapping addresses to their info
    """
    # Get unique addresses from the specified column
    unique_addresses = df[col].unique().sort().to_list()

    logger.info(f"Found {len(unique_addresses)} unique addresses in column '{col}'")

    address_info = {}
    info = info_dict.get(chain)
    cache_dir = Path(f"cache/{info['folder']}")

    # Separate cached and non-cached addresses
    cached_addresses = []
    non_cached_addresses = []

    for address in unique_addresses:
        if address is None or address == "":
            continue

        cache_file = cache_dir / f"{address}.json"
        if cache_file.exists():
            cached_addresses.append(address)
        else:
            non_cached_addresses.append(address)

    logger.info(
        f"Found {len(cached_addresses)} cached addresses, {len(non_cached_addresses)} need fetching"
    )

    # Process cached addresses quickly
    for address in cached_addresses:
        cache_file = cache_dir / f"{address}.json"
        try:
            with open(cache_file, "r") as f:
                data = json.load(f)
            address_info[address] = data
        except json.JSONDecodeError as e:
            logger.warning(
                f"Invalid cache file for {address}, will fetch fresh data: {e}"
            )
            non_cached_addresses.append(address)

    logger.info(f"Loaded {len(cached_addresses)} addresses from cache")

    # Process non-cached addresses with API calls
    for i, address in enumerate(non_cached_addresses, 1):
        logger.info(f"Fetching address {i}/{len(non_cached_addresses)}: {address}")

        # Fetch info (will call API and cache result)
        info_data = get_hyper_address_info(address, chain)

        if info_data:
            address_info[address] = info_data
        else:
            logger.warning(f"Failed to fetch info for address: {address}")

    logger.info(f"Successfully fetched info for {len(address_info)} addresses")
    return address_info


def prep_label_df(address_info: Dict[str, Dict]):
    info_list = []
    for info in address_info.values():
        vals = {
            "wallet_address": info.get("hash"),
            "ens": info.get("ens_domain_name"),
            "is_contract": info.get("is_contract"),
            "proxy_type": info.get("proxy_type"),
            "name": info.get("name"),
            "name_2": ", ".join(
                [
                    x.get("name")
                    for x in info.get("implementations", [])
                    if x.get("name")
                ]
            ),
        }
        info_list.append(vals)
        # break
    return pl.DataFrame(info_list)


if __name__ == "__main__":
    ### will need only once to bulk load token holders
    # if REFRESH_TOKENS_HOLDERS:
    #     bulk_load()

    # manual check from there on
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
    hyperevm_address_info = fetch_addresses_info(df, "wallet_address", "hyperevm")
    ethereum_address_info = fetch_addresses_info(df, "wallet_address", "ethereum")

    hy_df = prep_label_df(hyperevm_address_info)
    hy_df.write_csv("tests/intergrations_detect/prep_hyperevm_address_info.csv")
    logger.info(f"Hyperevm address info dataframe:\n{hy_df}")

    eth_df = prep_label_df(ethereum_address_info)
    eth_df.write_csv("tests/intergrations_detect/prep_ethereum_address_info.csv")
    logger.info(f"Ethereum address info dataframe:\n{eth_df}")

    # egs:
    #     0x000000000000c9B3E2C3Ec88B1B4c0cD853f4321
    #     0xFee2D4498085581DDE097b9924E4E3544682D767
