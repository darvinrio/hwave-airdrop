import time
import traceback
from typing import Any, Dict, List, Optional, Union

import polars as pl
import requests
from loguru import logger
from requests.exceptions import (
    ConnectionError,
    HTTPError,
    JSONDecodeError,
    RequestException,
    Timeout,
)

# from utils.checksum import safe_checksum_address


def fetch_hyperscan_paginated_to_df(
    token_address: str,
    page_size: int = 50,
    max_pages: Optional[int] = None,
    retries: int = 3,
    backoff: Union[int, List[int]] = 3,
    sanitize_output: bool = True,
    strict_sanitization: bool = False,
    min_balance_threshold: Optional[int] = None,
) -> pl.DataFrame:
    """
    Fetch paginated token holder data from Hyperscan API and return a DataFrame.

    Args
    ----
    token_address : str
        The token contract address to fetch holders for.
    page_size : int, default 50
        Number of records per page request (max 50 for Hyperscan).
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
    min_balance_threshold : int, optional
        Minimum token balance threshold in wei. Holders with balance below this value
        will be filtered out. If None, no filtering is applied. Must be an integer
        (wei format), not a float.

    Returns
    -------
    pd.DataFrame
        DataFrame with wallet_address and token_value columns.
    """

    # Validate min_balance_threshold is an integer (wei format)
    if min_balance_threshold is not None and isinstance(min_balance_threshold, float):
        raise ValueError(
            "min_balance_threshold must be an integer in wei format, not a float. "
            "For example, use 1000000000000000000 for 1 token (18 decimals)."
        )

    # Normalize backoff
    if isinstance(backoff, int):
        backoff = [backoff] * (retries - 1)

    all_rows = []
    address_hash = None
    items_count = None
    value = None
    page_count = 0

    while True:
        # Check if we've hit max pages limit
        if max_pages and page_count >= max_pages:
            logger.error(f"Reached maximum pages limit ({max_pages})")
            break

        # Build URL with pagination params
        base_url = f"https://www.hyperscan.com/api/v2/tokens/{token_address}/holders"
        params: Dict[str, str] = {}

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

        # Headers for the request
        headers = {"accept": "application/json"}

        page_data = _fetch_single_page(
            url_with_params, headers, retries, backoff, page_count + 1
        )

        if not page_data:
            logger.error(f"Failed to fetch page {page_count + 1}")
            break

        # Extract rows from response
        try:
            items = page_data.get("items", [])
            next_page_params = page_data.get("next_page_params", {})

            if not items:
                logger.debug("No more items returned, ending pagination")
                break

            # Process items and extract relevant data
            processed_items = []
            should_stop_pagination = False

            for item in items:
                address_info = item.get("address", {})
                wallet_hash = address_info.get("hash")
                token_value = item.get("value")

                # Apply balance threshold filter if specified
                if min_balance_threshold is not None and token_value is not None:
                    try:
                        token_value_int = int(token_value)
                        if token_value_int < min_balance_threshold:
                            # Since API is sorted, all remaining items will be below threshold
                            should_stop_pagination = True
                            break
                    except (ValueError, TypeError):
                        logger.warning(
                            f"Could not convert token_value '{token_value}' to int for threshold comparison"
                        )
                        continue

                if wallet_hash:
                    processed_items.append(
                        {
                            "wallet_address": wallet_hash,
                            "token_value": token_value,
                            "is_contract": address_info.get("is_contract", False),
                            "is_scam": address_info.get("is_scam", False),
                            "is_verified": address_info.get("is_verified", False),
                            "ens_domain_name": address_info.get("ens_domain_name"),
                        }
                    )

            all_rows.extend(processed_items)
            page_count += 1
            logger.debug(
                f"Fetched page {page_count} with {len(items)} items (total: {len(all_rows)})"
            )

            # Log filtering information if threshold is applied
            if min_balance_threshold is not None:
                if should_stop_pagination:
                    logger.debug(
                        f"Fetched page {page_count} with {len(processed_items)} items above threshold {min_balance_threshold}. "
                        f"Stopping pagination as remaining items are below threshold (total: {len(all_rows)})"
                    )
                else:
                    filtered_count = len(items) - len(processed_items)
                    logger.debug(
                        f"Fetched page {page_count} with {len(items)} items, "
                        f"filtered {filtered_count} below threshold {min_balance_threshold}, "
                        f"kept {len(processed_items)} (total: {len(all_rows)})"
                    )
            else:
                logger.debug(
                    f"Fetched page {page_count} with {len(items)} items (total: {len(all_rows)})"
                )

            # Stop pagination if threshold was reached (sorted API optimization)
            if should_stop_pagination:
                break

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
            logger.error(traceback.format_exc())
            break

    if not all_rows:
        logger.warning("No data retrieved from Hyperscan API")
        return pl.DataFrame(
            schema={
                "wallet_address": pl.String,
                "token_value": pl.String,
            }
        )

    # Convert to DataFrame
    try:
        df = pl.DataFrame(all_rows)

        if "wallet_address" not in df.columns:
            logger.error("No 'wallet_address' field found in processed data")
            return pl.DataFrame(
                schema={
                    "wallet_address": pl.String,
                    "token_value": pl.String,
                }
            )

        # Apply address checksum
        # df = df.with_columns(
        #     pl.col("wallet_address").map_elements(safe_checksum_address, return_dtype=pl.String)
        # )

        # Drop duplicates, nulls, sort
        result_df = (
            df.unique()
            .filter(pl.col("wallet_address").is_not_null())
            .sort("wallet_address")
        )

        logger.info(
            f"Successfully processed {len(result_df)} unique wallet addresses from {page_count} pages"
        )

        return result_df

    except Exception as e:
        logger.error(f"Error converting data to DataFrame: {e}")
        logger.error(traceback.format_exc())
        return pl.DataFrame(
            schema={
                "wallet_address": pl.String,
                "token_value": pl.String,
            }
        )


def _fetch_single_page(
    url: str,
    headers: Dict[str, str],
    retries: int,
    backoff: List[int],
    page_num: int,
) -> Optional[Dict[str, Any]]:
    """
    Fetch a single page with retry logic.
    """
    for attempt in range(1, retries + 1):
        try:
            logger.debug(f"Attempting page {page_num}, attempt {attempt}/{retries}")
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
            logger.error(traceback.format_exc())
            return None

    return None


# Integration with your existing load_api_sources pattern
def load_hyperscan_api_sources():
    """
    Load token holder data from Hyperscan API endpoints and save to CSV cache.
    """
    # Example token address - replace with the actual token you want to track
    token_address = "0xbc4a26ba78ce05E8bCbF069Bbb87FB3E1dAC8DF8"

    try:
        hyperscan_df = fetch_hyperscan_paginated_to_df(
            token_address=token_address,
            page_size=50,  # Max allowed by Hyperscan
            max_pages=None,  # Fetch all pages
            sanitize_output=True,
            strict_sanitization=False,
        )

        if hyperscan_df.is_empty():
            logger.warning("Hyperscan API returned empty df, not updating data")
        else:
            # Save to CSV cache
            # output_path = "services/bonus/multiplier_sources/hyperscan.csv"
            # hyperscan_df.to_csv(output_path, index=False)
            # logger.info(f"Saved {len(hyperscan_df)} records to {output_path}")
            logger.info(f"Fetched {len(hyperscan_df)} records from Hyperscan API")

    except Exception as e:
        logger.error(f"Error loading Hyperscan API sources: {e}")
        logger.error(traceback.format_exc())


# Example usage
if __name__ == "__main__":
    load_hyperscan_api_sources()
