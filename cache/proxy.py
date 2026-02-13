from sources.api.dune_fetch_claims import fetch_dune_query_result
from schema.hyperlend_points import HyperLendPoints
import os
from loguru import logger
from dotenv import load_dotenv
import polars as pl

from sources.api.hyperlend_points_endpoint import fetch_hyperlend_points_for_addresses
from sources.api.referral_map_endpoint import fetch_hyperwave_referrals_paginated_to_df
from sources.api.sentio_endpoint import fetch_sentio_paginated_to_df
from sources.api.hyperscan_contracts_endpoint import (
    fetch_hyperscan_contracts_paginated_to_df,
)

load_dotenv()
_sentio_key = os.getenv("SENTIO_API_KEY")
_dune_key = os.getenv("DUNE_API_KEY")
if _sentio_key is None:
    raise ValueError("SENTIO_API_KEY not found in environment variables")
_hyperlend_key = os.getenv("HYPERLEND_API_KEY")
if _hyperlend_key is None:
    raise ValueError("HYPERLEND_API_KEY not found in environment variables")
if _dune_key is None:
    raise ValueError("DUNE_API_KEY not found in environment variables")
SENTIO_API_KEY: str = _sentio_key
DUNE_API_KEY: str = _dune_key
HYPERLEND_API_KEY: str = _hyperlend_key


def get_account_endpoint_data(
    source, historical=False, refresh=False, cache_dir="cache/data"
) -> pl.DataFrame:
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
    return get_lazy_account_endpoint_data(
        source, historical, refresh, cache_dir
    ).collect()


def get_lazy_account_endpoint_data(
    source, historical=False, refresh=False, cache_dir="cache/data"
) -> pl.LazyFrame:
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
    if historical:
        cache_path = os.path.join(
            cache_dir, f"1_{source}__endpoint_account_historical_staging.csv"
        )
    if os.path.exists(cache_path) and not refresh:
        logger.debug(f"Loading cached data from {cache_path}")
        return pl.scan_csv(cache_path, infer_schema_length=0)
    hwhype_endpoint = f"https://endpoint.sentio.xyz/swell-network/{source}/account_latest_endpoint_staging"
    endpoint_params = {}
    if historical:
        hwhype_endpoint = f"https://endpoint.sentio.xyz/swell-network/{source}_dash/endpoint_account_historical_staging"
        endpoint_params = {"end_date": "2027-10-01", "start_date": "2025-01-01"}
    hwhype_df = fetch_sentio_paginated_to_df(
        hwhype_endpoint, SENTIO_API_KEY, endpoint_params=endpoint_params
    )
    if hwhype_df.is_empty():
        logger.warning("hwhype sentio api return empty df, not updating data")
        return pl.LazyFrame()
    hwhype_df.write_csv(cache_path)
    logger.info(f"Fetched and cached data to {cache_path}")
    return pl.scan_csv(cache_path, infer_schema_length=0)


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
        logger.debug(f"Loading cached data from {cache_path}")
        return pl.read_csv(cache_path, infer_schema_length=0)

    # referral_endpoint = "https://referral-service-api.hyperwavefi.xyz/api/v1/internal/referral/leaderboard/season1"
    referral_endpoint = "https://referral-service-api.hyperwavefi.xyz/api/v1/internal/referral/leaderboard/season2"
    referral_df = fetch_hyperwave_referrals_paginated_to_df(
        referral_endpoint,
    )
    if referral_df.is_empty():
        logger.warning("Referral Api return empty df, not updating data")
    else:
        referral_df.write_csv(cache_path)
        logger.info(f"Fetched and cached data to {cache_path}")
    return pl.read_csv(cache_path, infer_schema_length=0)


def get_jigsaw_mapping_data(refresh=False, cache_dir="cache/data"):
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
    cache_path = os.path.join(cache_dir, "3_jigsaw_mapping.csv")
    if os.path.exists(cache_path) and not refresh:
        logger.debug(f"Loading cached data from {cache_path}")
        return pl.read_csv(cache_path, infer_schema_length=0)
    jigsaw_mapping_endpoint = "https://endpoint.sentio.xyz/swell-network/jigsaw_1_dash/holding_address_mapping"
    jigsaw_mapping_df = fetch_sentio_paginated_to_df(
        jigsaw_mapping_endpoint,
        SENTIO_API_KEY,
    )
    if jigsaw_mapping_df.is_empty():
        logger.warning("jigsaw mapping sentio api return empty df, not updating data")
        return None
    jigsaw_mapping_df.write_csv(cache_path)
    logger.info(f"Fetched and cached data to {cache_path}")
    return pl.read_csv(cache_path, infer_schema_length=0)


def get_hyperscan_contracts_data(refresh=False, cache_dir="cache/data"):
    """
    Fetches and caches smart contracts data from the Hyperscan API.

    Parameters:
        refresh (bool, optional): If True, forces a refresh and fetches new data from the endpoint. Defaults to False.
        cache_dir (str, optional): Directory to store cached data. Defaults to "cache/data".

    Returns:
        pl.DataFrame or None: The smart contracts data as a Polars DataFrame, or None if the fetched data is empty.

    Side Effects:
        - Creates the cache directory if it does not exist.
        - Reads from or writes to a CSV file in the cache directory.
        - Logs information and warnings about data loading and fetching.
    """
    os.makedirs(cache_dir, exist_ok=True)
    cache_path = os.path.join(cache_dir, "4_hyperscan_contracts.csv")
    if os.path.exists(cache_path) and not refresh:
        logger.debug(f"Loading cached data from {cache_path}")
        return pl.read_csv(cache_path, infer_schema_length=0)

    contracts_df = fetch_hyperscan_contracts_paginated_to_df(
        page_size=50,
        max_pages=None,
        sanitize_output=True,
        strict_sanitization=False,
    )
    if contracts_df.is_empty():
        logger.warning("Hyperscan contracts API return empty df, not updating data")
        return None
    contracts_df.write_csv(cache_path)
    logger.info(f"Fetched and cached data to {cache_path}")
    return pl.read_csv(cache_path, infer_schema_length=0)


def get_hyperlend_points_data(
    addresses: list[str], refresh=False, cache_dir="cache/data"
) -> pl.LazyFrame:
    """
    Fetches and caches HyperLend points data for specified addresses.

    Parameters:
        addresses (list[str]): List of wallet addresses to fetch points for.
        refresh (bool, optional): If True, forces a refresh and fetches new data from the endpoint. Defaults to False.
        cache_dir (str, optional): Directory to store cached data. Defaults to "cache/data".

    Returns:
        pl.DataFrame or None: The HyperLend points history data as a Polars DataFrame, or None if the fetched data is empty.

    Side Effects:
        - Creates the cache directory if it does not exist.
        - Reads from or writes to a CSV file in the cache directory.
        - Logs information and warnings about data loading and fetching.
    """

    os.makedirs(cache_dir, exist_ok=True)
    cache_path = os.path.join(cache_dir, "5_hyperlend_points.csv")

    if os.path.exists(cache_path) and not refresh:
        logger.debug(f"Loading cached HyperLend points data from {cache_path}")
        return pl.scan_csv(cache_path, schema=HyperLendPoints)

    logger.info(f"Fetching HyperLend points data for {len(addresses)} addresses")
    hyperlend_df = fetch_hyperlend_points_for_addresses(
        addresses=addresses,
        api_key=HYPERLEND_API_KEY,
    )

    if hyperlend_df.is_empty():
        logger.warning("HyperLend API returned empty df, not updating data")
        return pl.LazyFrame()

    hyperlend_df.write_csv(cache_path)
    logger.info(f"Fetched and cached HyperLend points data to {cache_path}")
    return pl.scan_csv(cache_path, schema=HyperLendPoints)


def get_dune_query_result(
    query_id: int,
    refresh: bool = False,
    cache_dir: str = "cache/dune",
    schema_overrides: pl.Schema | None = None,
    timestamp_cols: list[str] | None = None,
) -> pl.LazyFrame:
    os.makedirs(cache_dir, exist_ok=True)
    cache_path = os.path.join(cache_dir, f"{query_id}.csv")
    if os.path.exists(cache_path) and not refresh:
        logger.debug(f"Loading cached data from {cache_path}")
        return pl.scan_csv(
            cache_path, infer_schema_length=0, schema_overrides=schema_overrides
        )

    claims_df = fetch_dune_query_result(
        query_id=query_id,
        DUNE_API_KEY=DUNE_API_KEY,
        schema_overrides=schema_overrides,
        timestamp_cols=timestamp_cols,
    ).collect()

    if claims_df.is_empty():
        logger.warning("Dune hwave claims query return empty df, not updating data")
        return pl.LazyFrame(schema_overrides=schema_overrides)

    claims_df.write_csv(cache_path)
    logger.info(f"Fetched and cached data to {cache_path}")
    return pl.scan_csv(
        cache_path, infer_schema_length=0, schema_overrides=schema_overrides
    )
