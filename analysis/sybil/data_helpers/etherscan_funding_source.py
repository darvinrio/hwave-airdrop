import json
import os
import time
import traceback
from pathlib import Path
from typing import Any, Dict, List, Optional

import polars as pl
import requests
from dotenv import load_dotenv
from loguru import logger
from requests.exceptions import (
    ConnectionError,
    HTTPError,
    JSONDecodeError,
    RequestException,
    Timeout,
)

from utils.rate_limiter import RateLimiter

load_dotenv()
ETHERSCAN_API_KEY = os.getenv("ETHERSCAN_API_KEY")

# Rate limiter for Etherscan API (5 calls per second)
etherscan_rate_limiter = RateLimiter(max_requests_per_second=5)


def fetch_funding_sources_for_addresses(
    addresses: List[str],
    api_key: str,
    cache_dir: str = "cache/hyperevm_funding",
    retries: int = 3,
    backoff: float = 1.0,
    force_refresh: bool = False,
) -> pl.DataFrame:
    """
    Fetch funding source information for a list of addresses from Etherscan API.
    Uses JSON cache files to prevent data loss and avoid re-fetching already processed addresses.

    Args:
        addresses: List of Ethereum addresses to check funding sources for
        api_key: Etherscan API key
        cache_dir: Directory to store JSON cache files
        retries: Number of retry attempts for failed requests
        backoff: Base delay for exponential backoff between retries
        force_refresh: If True, ignore cache and re-fetch all addresses

    Returns:
        pl.DataFrame with columns: address, block, timeStamp, fundingAddress, fundingTxn, value
    """
    # Create cache directory if it doesn't exist
    cache_path = Path(cache_dir)
    cache_path.mkdir(parents=True, exist_ok=True)

    all_results = []
    addresses_to_fetch = []

    # Check cache for existing data unless force_refresh is True
    if not force_refresh:
        for address in addresses:
            cache_file = cache_path / f"{address.lower()}.json"
            if cache_file.exists():
                try:
                    with open(cache_file, "r") as f:
                        cached_data = json.load(f)
                    if cached_data.get("status") == "success" and cached_data.get(
                        "data"
                    ):
                        funding_data = cached_data["data"]
                        funding_data["address"] = address
                        all_results.append(funding_data)
                        logger.debug(f"Loaded cached data for {address}")
                    elif cached_data.get("status") == "no_funding":
                        logger.debug(f"Cached 'no funding' result for {address}")
                        # Don't add to results but don't re-fetch either
                    else:
                        addresses_to_fetch.append(address)
                except Exception as e:
                    logger.warning(f"Error reading cache for {address}: {e}")
                    addresses_to_fetch.append(address)
            else:
                addresses_to_fetch.append(address)
    else:
        addresses_to_fetch = addresses.copy()

    logger.info(
        f"Found {len(all_results)} cached results, fetching {len(addresses_to_fetch)} addresses"
    )

    # Fetch data for addresses not in cache
    for i, address in enumerate(addresses_to_fetch):
        logger.debug(f"Processing address {i + 1}/{len(addresses_to_fetch)}: {address}")

        funding_data = _fetch_single_address_funding(address, api_key, retries, backoff)

        # Cache the result regardless of success/failure
        cache_file = cache_path / f"{address.lower()}.json"
        try:
            if funding_data:
                cache_data = {
                    "status": "success",
                    "address": address,
                    "data": funding_data,
                    "fetched_at": time.time(),
                }
                funding_data["address"] = address
                all_results.append(funding_data)
            else:
                cache_data = {
                    "status": "no_funding",
                    "address": address,
                    "data": None,
                    "fetched_at": time.time(),
                }

            with open(cache_file, "w") as f:
                json.dump(cache_data, f, indent=2)

        except Exception as e:
            logger.error(f"Error caching result for {address}: {e}")

    if not all_results:
        logger.warning("No funding data retrieved for any addresses")
        return pl.DataFrame(
            columns=[
                "address",
                "block",
                "timeStamp",
                "fundingAddress",
                "fundingTxn",
                "value",
            ]
        )

    # Convert to DataFrame
    try:
        df = pl.DataFrame(all_results)

        # Ensure proper column types
        df = df.with_columns(
            [
                pl.col("address").cast(pl.Utf8),
                pl.col("block").cast(pl.Int64),
                pl.col("timeStamp").cast(pl.Utf8),
                pl.col("fundingAddress").cast(pl.Utf8),
                pl.col("fundingTxn").cast(pl.Utf8),
                pl.col("value").cast(pl.Utf8),  # Keep as string to preserve precision
            ]
        )

        logger.info(f"Successfully processed funding data for {len(df)} addresses")
        return df

    except Exception as e:
        logger.error(f"Error converting funding data to DataFrame: {e}")
        logger.error(traceback.format_exc())

        # Even if DataFrame creation fails, the individual results are cached
        logger.info(
            f"Data cached individually for {len(all_results)} addresses in {cache_dir}"
        )
        return pl.DataFrame(
            columns=[
                "address",
                "block",
                "timeStamp",
                "fundingAddress",
                "fundingTxn",
                "value",
            ]
        )


def _fetch_single_address_funding(
    address: str,
    api_key: str,
    retries: int,
    backoff: float,
) -> Optional[Dict[str, Any]]:
    """
    Fetch funding source for a single address with retry logic and rate limiting.
    """
    url = "https://api.etherscan.io/v2/api"
    params = {
        "chainid": "1",
        "module": "account",
        "action": "fundedby",
        "address": address,
        "apikey": api_key,
    }

    for attempt in range(retries + 1):
        try:
            # Apply rate limiting before making the request
            etherscan_rate_limiter.wait_if_needed()

            logger.debug(
                f"Fetching funding data for {address}, attempt {attempt + 1}/{retries + 1}"
            )
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()

            data = response.json()

            # Check if the response indicates success
            if data.get("status") == "1" and data.get("message") == "OK":
                result = data.get("result", {})
                if result:
                    return {
                        "block": result.get("block"),
                        "timeStamp": result.get("timeStamp"),
                        "fundingAddress": result.get("fundingAddress"),
                        "fundingTxn": result.get("fundingTxn"),
                        "value": result.get("value"),
                    }
                else:
                    logger.debug(f"No funding data found for address {address}")
                    return None
            else:
                logger.warning(
                    f"API error for {address}: {data.get('message', 'Unknown error')}"
                )
                return None

        except (HTTPError, Timeout, ConnectionError, RequestException) as net_err:
            logger.warning(
                f"Network error for {address} (attempt {attempt + 1}): {net_err}"
            )

            if attempt < retries:
                delay = backoff * (2**attempt)  # Exponential backoff
                time.sleep(delay)
            else:
                logger.error(f"All retries failed for address {address}")

        except JSONDecodeError as json_err:
            logger.error(f"JSON decode error for {address}: {json_err}")
            return None

        except Exception as unexpected:
            logger.error(f"Unexpected error for {address}: {unexpected}")
            logger.error(traceback.format_exc())
            return None

    return None


def load_cached_funding_data(cache_dir: str = "cache/hyperevm_funding") -> pl.DataFrame:
    """
    Load all cached funding data from JSON files and return as DataFrame.
    Useful for recovering data after interruptions or analyzing cached results.

    Args:
        cache_dir: Directory containing JSON cache files

    Returns:
        pl.DataFrame with all successfully cached funding data
    """
    cache_path = Path(cache_dir)
    if not cache_path.exists():
        logger.warning(f"Cache directory {cache_dir} does not exist")
        return pl.DataFrame(
            columns=[
                "address",
                "block",
                "timeStamp",
                "fundingAddress",
                "fundingTxn",
                "value",
            ]
        )

    all_results = []
    json_files = list(cache_path.glob("*.json"))

    logger.info(f"Loading cached data from {len(json_files)} files")

    for json_file in json_files:
        try:
            with open(json_file, "r") as f:
                cached_data = json.load(f)

            if cached_data.get("status") == "success" and cached_data.get("data"):
                funding_data = cached_data["data"]
                funding_data["address"] = cached_data["address"]
                all_results.append(funding_data)

        except Exception as e:
            logger.warning(f"Error reading {json_file}: {e}")

    if not all_results:
        logger.warning("No valid cached funding data found")
        return pl.DataFrame(
            columns=[
                "address",
                "block",
                "timeStamp",
                "fundingAddress",
                "fundingTxn",
                "value",
            ]
        )

    try:
        df = pl.DataFrame(all_results)

        # Ensure proper column types
        df = df.with_columns(
            [
                pl.col("address").cast(pl.Utf8),
                pl.col("block").cast(pl.Int64),
                pl.col("timeStamp").cast(pl.Utf8),
                pl.col("fundingAddress").cast(pl.Utf8),
                pl.col("fundingTxn").cast(pl.Utf8),
                pl.col("value").cast(pl.Utf8),
            ]
        )

        logger.info(f"Successfully loaded {len(df)} cached funding records")
        return df

    except Exception as e:
        logger.error(f"Error converting cached data to DataFrame: {e}")
        logger.error(traceback.format_exc())
        return pl.DataFrame(
            columns=[
                "address",
                "block",
                "timeStamp",
                "fundingAddress",
                "fundingTxn",
                "value",
            ]
        )


# Example usage
if __name__ == "__main__":
    # Example addresses for testing
    test_addresses = [
        "0x8f5419c8797cbdecaf3f2f1910d192f4306d527d",
        "0x1234567890123456789012345678901234567890",  # Example address
    ]

    if ETHERSCAN_API_KEY:
        logger.info(f"Fetching funding sources for {len(test_addresses)} addresses")
        funding_df = fetch_funding_sources_for_addresses(
            addresses=test_addresses, api_key=ETHERSCAN_API_KEY
        )

        if not funding_df.is_empty():
            logger.info(f"Retrieved funding data for {len(funding_df)} addresses")
            logger.info(funding_df.head())

            # Save to CSV for analysis
            output_path = "analysis/sybil/csv/etherscan_funding_sources.csv"
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            funding_df.write_csv(output_path)
            logger.info(f"Saved funding data to {output_path}")
        else:
            logger.warning("No funding data retrieved")

        # Demonstrate loading cached data
        logger.info("Loading cached data...")
        cached_df = load_cached_funding_data()
        if not cached_df.is_empty():
            logger.info(f"Loaded {len(cached_df)} cached records")

    else:
        logger.error("ETHERSCAN_API_KEY not found in environment variables")
