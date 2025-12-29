import os
from typing import Optional
from loguru import logger
import requests
import polars as pl
from requests.exceptions import RequestException, HTTPError, Timeout, ConnectionError


def fetch_hyperlend_points_for_address(
    address: str,
    api_key: str,
    retries: int = 3,
    timeout: int = 15,
) -> Optional[pl.DataFrame]:
    """
    Fetch HyperLend points data for a specific address.

    Parameters:
        address (str): The wallet address to fetch points for.
        api_key (str): HyperLend API key.
        retries (int, optional): Number of retry attempts. Defaults to 3.
        timeout (int, optional): Request timeout in seconds. Defaults to 15.

    Returns:
        pl.DataFrame or None: DataFrame containing history data with address, rewards, rank metadata,
                              or None if the request fails.
    """
    base_url = "https://api.hyperlend.finance/privatePoints/rewards"
    params = {"addresses": address, "apiKey": api_key}

    for attempt in range(1, retries + 1):
        try:
            response = requests.get(base_url, params=params, timeout=timeout)
            response.raise_for_status()
            data = response.json()

            if data.get("error", True):
                logger.error(f"API returned error for address {address}: {data}")
                return None

            results = data.get("data", [])
            if not results or len(results) == 0:
                logger.warning(f"No data returned for address {address}")
                return None

            # Extract first result (should be only one for single address)
            result = results[0]
            address_result = result.get("address")
            rewards = result.get("rewards", 0)
            rank = result.get("rank")
            last_timestamp = result.get("lastTimestamp")
            tvl_in_usd = result.get("tvl_in_usd")
            history = result.get("history", [])

            if not history:
                logger.warning(f"No history data for address {address}")
                return None

            # Convert history to DataFrame
            history_df = pl.DataFrame(history)

            # Add metadata columns
            history_df = history_df.with_columns(
                pl.lit(address_result).alias("address"),
                pl.lit(rewards).alias("rewards"),
                pl.lit(rank).alias("rank"),
                pl.lit(last_timestamp*1000).alias("lastTimestamp"),
                pl.lit(tvl_in_usd).alias("tvl_in_usd"),
            )

            # Ensure totalPoints and referralPoints are float
            history_df = history_df.with_columns(
                pl.col("totalPoints").cast(pl.Float64),
                pl.col("referralPoints").cast(pl.Float64),
                pl.col("start").cast(pl.Datetime(time_unit="ms")),
                pl.col("end").cast(pl.Datetime(time_unit="ms")),
                pl.col("lastTimestamp").cast(pl.Datetime(time_unit="ms")),
            )

            # Verify sum of totalPoints matches rewards
            total_points_sum = history_df.select(pl.col("totalPoints").sum()).item()
            logger.info(
                f"Address {address}: rewards={rewards}, sum(totalPoints)={total_points_sum:.3f}"
            )

            # Check if they match (with small tolerance for floating point)
            if abs(total_points_sum - rewards) > 0.01:
                logger.warning(
                    f"Mismatch for {address}: rewards={rewards} vs sum(totalPoints)={total_points_sum:.3f}"
                )
            else:
                logger.info(f"Verification passed for {address}")

            return history_df

        except (HTTPError, Timeout, ConnectionError, RequestException) as net_err:
            logger.warning(
                f"[Attempt {attempt}/{retries}] Network error fetching HyperLend points for {address}: {net_err}"
            )
            if attempt < retries:
                continue
        except Exception as e:
            logger.error(
                f"Unexpected error fetching HyperLend points for {address}: {e}"
            )
            return None

    logger.error(
        f"All retries failed for address {address}; returning None."
    )
    return None


def fetch_hyperlend_points_for_addresses(
    addresses: list[str],
    api_key: str,
    retries: int = 3,
    timeout: int = 15,
) -> pl.DataFrame:
    """
    Fetch HyperLend points data for multiple addresses.

    Parameters:
        addresses (list[str]): List of wallet addresses to fetch points for.
        api_key (str): HyperLend API key.
        retries (int, optional): Number of retry attempts. Defaults to 3.
        timeout (int, optional): Request timeout in seconds. Defaults to 15.

    Returns:
        pl.DataFrame: Combined DataFrame containing history data for all addresses.
    """
    all_dataframes = []

    for address in addresses:
        logger.info(f"Fetching HyperLend points for address: {address}")
        df = fetch_hyperlend_points_for_address(
            address=address,
            api_key=api_key,
            retries=retries,
            timeout=timeout,
        )
        if df is not None:
            all_dataframes.append(df)

    if not all_dataframes:
        logger.warning("No data fetched for any address")
        return pl.DataFrame()

    # Combine all dataframes
    combined_df = pl.concat(all_dataframes, how="vertical")
    logger.info(f"Successfully fetched data for {len(all_dataframes)} addresses")

    return combined_df
