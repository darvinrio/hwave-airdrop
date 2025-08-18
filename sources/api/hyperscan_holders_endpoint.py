import os
import time
import traceback
from typing import Union, List, Optional, Dict, Any
from loguru import logger
import requests
import polars as pl
from requests.exceptions import (
    RequestException,
    HTTPError,
    Timeout,
    ConnectionError,
    JSONDecodeError,
)

from utils.checksum import safe_checksum_address


def fetch_hyperscan_holders_to_df(
    endpoint_url: str,
    page_size: int = 50,  # default is 50 for Hyperscan
    max_pages: Optional[int] = None,
    retries: int = 3,
    backoff: Union[int, List[int]] = 3,
    sanitize_output: bool = True,
    strict_sanitization: bool = False,
) -> pl.DataFrame:
    """
    Fetch paginated holders data from Hyperscan API and return a DataFrame.

    Args
    ----
    endpoint_url : str
        The Hyperscan API endpoint URL (without pagination params).
    page_size : int, default 50
        Number of records per page request.
    max_pages : int, optional
        Maximum number of pages to fetch. If None, fetches all pages.
    retries : int, default 3
        Number of retry attempts for network errors.
    backoff : int | list[int], default 3
        Backoff delay between retries.
    sanitize_output : bool, default True
        Whether to sanitize output for CSV injection prevention.
    strict_sanitization : bool, default False
        Use strict sanitization mode.

    Returns
    -------
    pl.DataFrame
        DataFrame with address, value, and selected metadata columns.
    """

    if isinstance(backoff, int):
        backoff = [backoff] * (retries - 1)

    all_rows = []
    page_count = 0
    address_hash_cursor = None

    while True:
        if max_pages and page_count >= max_pages:
            logger.info(f"Reached maximum pages limit ({max_pages})")
            break

        params = {
            "limit": str(page_size),  # Hyperscan typically uses 'limit'
        }
        if address_hash_cursor:
            params["address_hash"] = address_hash_cursor

        url_with_params = endpoint_url
        if params:
            url_with_params += "?" + "&".join([f"{k}={v}" for k, v in params.items()])

        headers = {"accept": "application/json"}

        page_data = _fetch_single_hyperscan_page(
            url_with_params, headers, retries, backoff, page_count + 1
        )

        if not page_data:
            logger.error(f"Failed to fetch page {page_count + 1}")
            break

        try:
            items = page_data.get("items", [])
            if not items:
                logger.info("No more items returned, ending pagination")
                break

            for item in items:
                address_data = item.get("address", {})
                address_hash = address_data.get("hash")
                value = item.get("value")
                # Optionally add more fields (ens_domain_name, is_contract...) as needed
                all_rows.append(
                    {
                        "address": address_hash,
                        "value": value,
                        # "ens_domain_name": address_data.get("ens_domain_name"),
                        # "is_contract": address_data.get("is_contract"),
                        # Add more if needed
                    }
                )

            page_count += 1

            logger.info(
                f"Fetched page {page_count} with {len(items)} items "
                f"(total: {len(all_rows)})"
            )

            # Update cursor for next page
            next_page = page_data.get("next_page_params", {})
            address_hash_cursor = next_page.get("address_hash")
            if not address_hash_cursor:
                logger.info("No next page cursor, ending pagination")
                break

        except Exception as e:
            logger.error(f"Error processing page {page_count + 1}: {e}")
            logger.debug(traceback.format_exc())
            break

    if not all_rows:
        logger.warning("No data retrieved from Hyperscan API")
        return pl.DataFrame(schema={"address": pl.String, "value": pl.String})

    try:
        df = pl.DataFrame(all_rows)

        # Apply address checksum if desired
        if "address" in df.columns:
            df = df.with_columns(
                pl.col("address").map_elements(
                    safe_checksum_address, return_dtype=pl.String
                )
            )

        # Optionally, convert value to float or int
        if "value" in df.columns:
            df = df.with_columns(pl.col("value").cast(pl.Float64))

        return df

    except Exception as e:
        logger.error(f"Error converting data to DataFrame: {e}")
        logger.debug(traceback.format_exc())
        return pl.DataFrame(schema={"address": pl.String, "value": pl.String})


def _fetch_single_hyperscan_page(
    url: str,
    headers: Dict[str, str],
    retries: int,
    backoff: List[int],
    page_num: int,
) -> Optional[Dict[str, Any]]:
    """
    Fetch a single page with retry logic for Hyperscan.
    """
    for attempt in range(1, retries + 1):
        try:
            logger.debug(
                f"Attempting page {page_num}, attempt {attempt}/{retries}, URL: {url}"
            )
            response = requests.get(url, headers=headers, timeout=30)
            response.raise_for_status()
            return response.json()
        except (HTTPError, Timeout, ConnectionError, RequestException) as net_err:
            logger.warning(
                f"[Page {page_num}, Attempt {attempt}/{retries}] Network error: {net_err}"
            )
            if attempt < retries:
                delay = (
                    backoff[attempt - 1] if attempt - 1 < len(backoff) else backoff[-1]
                )
                time.sleep(delay)
            else:
                logger.error(f"All retries failed for page {page_num}")
        except JSONDecodeError as json_err:
            logger.error(f"JSON decode error for page {page_num}: {json_err}")
            return None
        except Exception as unexpected:
            logger.error(f"Unexpected error for page {page_num}: {unexpected}")
            return None
    return None


# Integration with your existing load_api_sources pattern
def load_hyperscan_holders(token_address: str, cache_dir="cache/data", refresh=False):
    """
    Load data from Hyperscan holders endpoint and save to CSV cache.
    """
    # Example endpoint format:
    # https://www.hyperscan.com/api/v2/tokens/{token_address}/holders
    endpoint_url = f"https://www.hyperscan.com/api/v2/tokens/{token_address}/holders"

    os.makedirs(cache_dir, exist_ok=True)
    cache_path = os.path.join(cache_dir, f"{token_address}__holders.csv")

    if os.path.exists(cache_path) and not refresh:
        logger.info(f"Loading cached data from {cache_path}")
        return pl.read_csv(cache_path)

    try:
        holders_df = fetch_hyperscan_holders_to_df(endpoint_url)
        if holders_df.is_empty():
            logger.warning("Hyperscan API returned empty df, not updating data")
        else:
            holders_df.write_csv(cache_path)
            logger.info(f"Saved {len(holders_df)} records to {cache_path}")
        return holders_df
    except Exception as e:
        logger.error(f"Error loading Hyperscan holders: {e}")
        return None


# Example usage
if __name__ == "__main__":
    token_address = "0xbc4a26ba78ce05E8bCbF069Bbb87FB3E1dAC8DF8"
    load_hyperscan_holders(token_address)
