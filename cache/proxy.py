import os
from venv import logger
from dotenv import load_dotenv
import polars as pl

from sources.api.referral_map_endpoint import fetch_hyperwave_referrals_paginated_to_df
from sources.api.sentio_endpoint import fetch_sentio_paginated_to_df
from sources.api.hyperscan_holders_endpoint import load_hyperscan_holders

load_dotenv()
SENTIO_API_KEY = os.getenv("SENTIO_API_KEY")


def get_account_endpoint_data(source, refresh=False, cache_dir="cache/data"):
    """
    Fetches and caches account endpoint data for a specified source.

    Parameters:
        source (str): The data source identifier (e.g., 'hwhype_999' or 'hwhlp_999').
        refresh (bool, optional): If True, forces a refresh and fetches new data from the endpoint. Defaults to False.
        cache_dir (str, optional): Directory to store cached data. Defaults to "cache".

    Returns:
        pl.DataFrame or None: The account endpoint data as a Polars DataFrame, or None if the fetched data is empty.

    Side Effects:
        - Creates the cache directory if it does not exist.
        - Reads from or writes to a CSV file in the cache directory.
        - Logs information and warnings about data loading and fetching.
    """
    os.makedirs(cache_dir, exist_ok=True)
    cache_path = os.path.join(cache_dir, f"1_{source}__account_latest_endpoint.csv")
    if os.path.exists(cache_path) and not refresh:
        logger.info(f"Loading cached data from {cache_path}")
        return pl.read_csv(cache_path)
    hwhype_endpoint = (
        f"https://endpoint.sentio.xyz/swell-network/{source}/account_latest_endpoint"
    )
    hwhype_df = fetch_sentio_paginated_to_df(
        hwhype_endpoint,
        SENTIO_API_KEY,
    )
    if hwhype_df.is_empty():
        logger.warning("hwhype sentio api return empty df, not updating data")
        return None
    hwhype_df.write_csv(cache_path)
    logger.info(f"Fetched and cached data to {cache_path}")
    return pl.read_csv(cache_path)


def get_referral_map_data(refresh=False, cache_dir="cache/data"):
    """
    Fetches and caches referral map data from the Hyperwave API.

    Parameters:
        refresh (bool, optional): If True, forces a refresh and fetches new data from the endpoint. Defaults to False.
        cache_dir (str, optional): Directory to store cached data. Defaults to "cache/data".

    Returns:
        pl.DataFrame or None: The referral map data as a Polars DataFrame, or None if the fetched data is empty.

    Side Effects:
        - Creates the cache directory if it does not exist.
        - Reads from or writes to a CSV file in the cache directory.
        - Logs information and warnings about data loading and fetching.
    """
    os.makedirs(cache_dir, exist_ok=True)
    cache_path = os.path.join(cache_dir, "2_hyperwave_referrals.csv")
    if os.path.exists(cache_path) and not refresh:
        logger.info(f"Loading cached data from {cache_path}")
        return pl.read_csv(cache_path)

    referral_endpoint = "https://referral-service-api.hyperwavefi.xyz/api/v1/internal/referral/leaderboard"
    referral_df = fetch_hyperwave_referrals_paginated_to_df(
        referral_endpoint,
    )
    if referral_df.is_empty():
        logger.warning("hwhype sentio api return empty df, not updating data")
        return None
    referral_df.write_csv(cache_path)
    logger.info(f"Fetched and cached data to {cache_path}")
    return pl.read_csv(cache_path)


def get_hyperscan_holders(token_address, refresh=False, cache_dir="cache/data"):
    """
    Fetches and caches Hyperscan holders data for a specified token address.

    Parameters:
        token_address (str): The token address to fetch holders for.
        refresh (bool, optional): If True, forces a refresh and fetches new data from the endpoint. Defaults to False.
        cache_dir (str, optional): Directory to store cached data. Defaults to "cache/data".

    Returns:
        pl.DataFrame or None: The Hyperscan holders data as a Polars DataFrame, or None if the fetched data is empty.

    Side Effects:
        - Creates the cache directory if it does not exist.
        - Reads from or writes to a CSV file in the cache directory.
        - Logs information and warnings about data loading and fetching.
    """
    os.makedirs(cache_dir, exist_ok=True)
    cache_path = os.path.join(cache_dir, f"3_{token_address}__holders.csv")
    if os.path.exists(cache_path) and not refresh:
        logger.info(f"Loading cached data from {cache_path}")
        return pl.read_csv(cache_path)

    holders_df = load_hyperscan_holders(
        token_address, cache_dir=cache_dir, refresh=refresh
    )
    if holders_df.is_empty():
        logger.warning("Hyperscan API returned empty df, not updating data")
        return None
    holders_df.write_csv(cache_path)
    logger.info(f"Fetched and cached data to {cache_path}")
    return pl.read_csv(cache_path)
