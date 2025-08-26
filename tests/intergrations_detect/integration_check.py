from typing import Dict
import polars as pl
from loguru import logger
import json
from pathlib import Path

from cache.proxy import get_account_endpoint_data
from calc.filter import get_blacklist_data
from config import CACHE_DIR, REFRESH
from tests.intergrations_detect.blockscout.address_info import get_blockscout_endpoint_address_info
from tests.intergrations_detect.blockscout.holders import fetch_token_holders_address_info

REFRESH_TOKENS_HOLDERS = False

info_dict = {
    "hyperevm": {"url": "www.hyperscan.com", "folder": "hyperscan_address_info"},
    "ethereum": {"url": "eth.blockscout.com", "folder": "ethereum_address_info"},
}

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


if __name__ == "__main__":
    # bulk loading using blacklist for holder addresses
    blacklist_df = get_blacklist_data()
    ignore_list = [
        "0xB8CE59FC3717ada4C02eaDF9682A9e934F625ebb",  # USDT0 token
        "0x5d3a1Ff2b6BAb83b63cd9AD0787074081a52ef34",  # USDe token
        "0xb50A96253aBDF803D85efcDce07Ad8becBc52BD5",  # USDhl token
        "0xca79db4B49f608eF54a5CB813FbEd3a6387bC645",  # USDxl token
        "0xdAC17F958D2ee523a2206206994597C13D831ec7",  # USDT mainnet token
    ]
    info = info_dict.get("hyperevm")
    if REFRESH_TOKENS_HOLDERS:
        for row in blacklist_df.iter_rows(named=True):
            wallet_address = row["wallet_address"]
            if wallet_address not in ignore_list:
                logger.info(
                    f"Fetching token holders for blacklisted address: {wallet_address}"
                )
                fetch_token_holders_address_info(
                    wallet_address, info["url"], info["folder"]
                )
            else:
                logger.info(f"Skipping ignored blacklisted address: {wallet_address}")

    # manual check from there on
    hwhype_df = get_account_endpoint_data(
        "hwhype_999", refresh=REFRESH, cache_dir=CACHE_DIR
    )
    hwhlp_df = get_account_endpoint_data(
        "hwhlp_999", refresh=REFRESH, cache_dir=CACHE_DIR
    )

    logger.success("Data fetched successfully.")

    # concatenate the two dataframes and add a base_asset column
    hwhlp_df = hwhlp_df.with_columns(pl.lit("hwhlp").alias("base_asset"))
    hwhype_df = hwhype_df.with_columns(pl.lit("hwhype").alias("base_asset"))
    df = pl.concat([hwhype_df, hwhlp_df], how="vertical")
    address_info = fetch_addresses_info(df, "wallet_address", "hyperevm")
