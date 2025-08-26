import time
from typing import Dict
import polars as pl
from loguru import logger
import requests
import json
import os
from pathlib import Path

from cache.proxy import get_account_endpoint_data
from calc.filter import get_blacklist_data
from config import CACHE_DIR, REFRESH
from utils.rate_limiter import RateLimiter

hyperscan_rate_limiter = RateLimiter(max_requests_per_second=10)
REFRESH_TOKENS_HOLDERS = False

info_dict = {
    "hyperevm": {"url": "www.hyperscan.com", "folder": "hyperscan_address_info"},
    "ethereum": {"url": "eth.blockscout.com", "folder": "ethereum_address_info"},
}


def get_blockscout_endpoint_address_info(
    address: str, blockscout_url: str, folder: str
):
    """
    Fetch address information from Hyperscan API with exponential backoff retries
    """

    # Only required header for JSON response
    headers = {
        "accept": "application/json",
    }

    max_retries = 3
    base_delay = 1  # Start with 1 second delay

    for attempt in range(max_retries + 1):
        try:
            # Apply rate limiting before making the request
            hyperscan_rate_limiter.wait_if_needed()

            # Make the API request
            url = f"https://{blockscout_url}/api/v2/addresses/{address}"
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            # Parse JSON response
            data = response.json()

            # Store in cache/{folder}/<address>.json
            cache_dir = Path(f"cache/{folder}")
            cache_dir.mkdir(parents=True, exist_ok=True)
            cache_file = cache_dir / f"{address}.json"
            with open(cache_file, "w") as f:
                json.dump(data, f, indent=2)

            # logger.info(f"Fetched and cached address info for {address}")
            return data
        except requests.exceptions.RequestException as e:
            # Don't retry on 404 errors
            if (
                hasattr(e, "response")
                and e.response is not None
                and e.response.status_code == 404
            ):
                logger.error(f"Address {address} not found (404), skipping: {e}")
                return None

            if attempt < max_retries:
                delay = base_delay * (2**attempt)  # Exponential backoff
                logger.warning(
                    f"Request failed for {address} (attempt {attempt + 1}/{max_retries + 1}), retrying in {delay}s: {e}"
                )
                time.sleep(delay)
            else:
                logger.error(
                    f"Failed to fetch address info for {address} after {max_retries + 1} attempts: {e}"
                )
                return None
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response for {address}: {e}")
            return None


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


def fetch_token_holders_address_info(
    token_address: str, blockscout_url: str, folder: str
):
    """
    Fetch token holders and extract their address metadata from Hyperscan API.

    Args:
        token_address: The token contract address to fetch holders for

    Returns:
        Dict mapping addresses to their metadata info
    """
    headers = {
        "accept": "application/json",
    }

    all_address_info = {}
    address_hash = None
    items_count = None
    value = None
    page_count = 0

    logger.info(f"Starting to fetch holders for token: {token_address}")

    while True:
        # Build URL with pagination params
        base_url = f"https://{blockscout_url}/api/v2/tokens/{token_address}/holders"
        params = {}

        # Add pagination parameters if we have them
        if address_hash:
            params["address_hash"] = address_hash
        if items_count is not None:
            params["items_count"] = str(items_count)
        if value is not None:
            params["value"] = str(value)

        url_with_params = base_url
        if params:
            url_with_params += "?" + "&".join([f"{k}={v}" for k, v in params.items()])

        max_retries = 3
        base_delay = 1
        page_data = None

        # Fetch single page with retry logic
        for attempt in range(max_retries + 1):
            try:
                # Apply rate limiting before making the request
                hyperscan_rate_limiter.wait_if_needed()

                logger.debug(
                    f"Fetching page {page_count + 1}, attempt {attempt + 1}/{max_retries + 1}"
                )
                response = requests.get(url_with_params, headers=headers, timeout=30)
                response.raise_for_status()
                page_data = response.json()
                break

            except requests.exceptions.RequestException as e:
                # Don't retry on 404 errors
                if (
                    hasattr(e, "response")
                    and e.response is not None
                    and e.response.status_code == 404
                ):
                    logger.error(
                        f"Page {page_count + 1} not found (404), stopping pagination: {e}"
                    )
                    return all_address_info

                if attempt < max_retries:
                    delay = base_delay * (2**attempt)
                    logger.warning(
                        f"Request failed for page {page_count + 1} (attempt {attempt + 1}/{max_retries + 1}), retrying in {delay}s: {e}"
                    )
                    time.sleep(delay)
                else:
                    logger.error(
                        f"Failed to fetch page {page_count + 1} after {max_retries + 1} attempts: {e}"
                    )
                    return all_address_info
            except json.JSONDecodeError as e:
                logger.error(
                    f"Failed to parse JSON response for page {page_count + 1}: {e}"
                )
                return all_address_info

        if not page_data:
            logger.error(f"Failed to fetch page {page_count + 1}")
            break

        try:
            items = page_data.get("items", [])
            next_page_params = page_data.get("next_page_params", {})

            if not items:
                logger.debug("No more items returned, ending pagination")
                break

            # Extract address info from each item
            for item in items:
                address_data = item.get("address", {})
                address_hash_item = address_data.get("hash")

                if address_hash_item:
                    # Store the complete address metadata
                    all_address_info[address_hash_item] = address_data

                    # Also cache individual address info
                    cache_dir = Path(f"cache/{folder}")
                    cache_dir.mkdir(parents=True, exist_ok=True)
                    cache_file = cache_dir / f"{address_hash_item}.json"
                    with open(cache_file, "w") as f:
                        json.dump(address_data, f, indent=2)

            page_count += 1
            logger.info(
                f"Processed page {page_count} with {len(items)} items (total addresses: {len(all_address_info)})"
            )

            # Update pagination parameters for next page
            if next_page_params:
                address_hash = next_page_params.get("address_hash")
                items_count = next_page_params.get("items_count")
                value = next_page_params.get("value")

                if not address_hash:
                    logger.debug(
                        "No address_hash in next_page_params, ending pagination"
                    )
                    break
            else:
                logger.debug("No next_page_params returned, ending pagination")
                break

        except Exception as e:
            logger.error(f"Error processing page {page_count + 1}: {e}")
            break

    logger.info(
        f"Successfully fetched address info for {len(all_address_info)} token holders from {page_count} pages"
    )
    return all_address_info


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
    info = info_dict.get("ethereum")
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
    address_info = fetch_addresses_info(df, "wallet_address", "ethereum")
