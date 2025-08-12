import time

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

from utils.sanitization import CSVSanitizer


def fetch_sentio_paginated_to_df(
    endpoint_url: str,
    api_key: str,
    page_size: int = 1000,
    max_pages: Optional[int] = None,
    retries: int = 3,
    backoff: Union[int, List[int]] = 3,
    sanitize_output: bool = True,
    strict_sanitization: bool = False,
) -> pl.DataFrame:
    """
    Fetch paginated data from Sentio API endpoint and return a DataFrame.

    Args
    ----
    endpoint_url : str
        The Sentio API endpoint URL (without pagination params).
    api_key : str
        API key for authentication.
    page_size : int, default 1000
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
        DataFrame with wallet_address column and other fields from API.
    """
    # Normalize backoff
    if isinstance(backoff, int):
        backoff = [backoff] * (retries - 1)

    # Initialize sanitizer
    sanitizer = (
        CSVSanitizer(strict_mode=strict_sanitization) if sanitize_output else None
    )

    all_rows = []
    cursor = None
    page_count = 0

    while True:
        # Check if we've hit max pages limit
        if max_pages and page_count >= max_pages:
            logger.info(f"Reached maximum pages limit ({max_pages})")
            break

        # Build URL with pagination params
        params = {
            "version": "0",
            "cache_policy.ttl_secs": "0",
            "cache_policy.refresh_ttl_secs": "0",
            "size": str(page_size),
            "engine": "DEFAULT",
        }

        if cursor:
            params["cursor"] = cursor

        url_with_params = f"{endpoint_url}?" + "&".join(
            [f"{k}={v}" for k, v in params.items()]
        )

        # Headers for the request
        headers = {"Content-Type": "application/json", "api-key": api_key}

        # Empty JSON body as per the curl example
        json_body = {}

        page_data = _fetch_single_page(
            url_with_params, headers, json_body, retries, backoff, page_count + 1
        )

        if not page_data:
            logger.error(f"Failed to fetch page {page_count + 1}")
            break

        # Extract rows from nested response
        try:
            sync_response = page_data.get("syncSqlResponse", {})
            result = sync_response.get("result", {})
            rows = result.get("rows", [])
            new_cursor = result.get("cursor")

            if not rows:
                logger.info("No more rows returned, ending pagination")
                break

            all_rows.extend(rows)
            page_count += 1
            logger.info(
                f"Fetched page {page_count} with {len(rows)} rows (total: {len(all_rows)})"
            )

            # Update cursor for next page
            if new_cursor and new_cursor != cursor:
                cursor = new_cursor
            else:
                logger.info("No new cursor returned, ending pagination")
                break

        except Exception as e:
            logger.error(f"Error processing page {page_count + 1}: {e}")
            break

    if not all_rows:
        logger.warning("No data retrieved from Sentio API")
        return pl.DataFrame(schema={"wallet_address": pl.String})

    # Convert to DataFrame
    try:
        df = pl.DataFrame(all_rows)

        # Rename account column to wallet_address for consistency
        if "account" in df.columns:
            df = df.rename({"account": "wallet_address"})

        if "wallet_address" not in df.columns:
            logger.error("No 'account' field found in API response")
            return pl.DataFrame(schema={"wallet_address": pl.String})

        # Apply address checksum
        df = df.with_columns(
            pl.col("wallet_address").map_elements(
                safe_checksum_address, return_dtype=pl.String
            )
        )

        # Remove duplicates and clean data
        result_df = (
            df.unique(subset=["wallet_address"])
            .drop_nulls(subset=pl.col("wallet_address"))
            .sort("wallet_address")
        )

        # Sanitize if requested
        if sanitize_output and sanitizer:
            result_df = sanitizer.sanitize_dataframe(result_df)
            validation = sanitizer.validate_sanitization(result_df)
            if not validation["is_safe"]:
                logger.warning(
                    f"Sanitization validation found {validation['issues_found']} issues"
                )

        logger.info(
            f"Successfully processed {len(result_df)} unique wallet addresses from {page_count} pages"
        )

        return result_df

    except Exception as e:
        logger.error(f"Error converting data to DataFrame: {e}")
        return pl.DataFrame(schema={"wallet_address": pl.String})


def _fetch_single_page(
    url: str,
    headers: Dict[str, str],
    json_body: Dict[str, Any],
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
            response = requests.post(url, headers=headers, json=json_body, timeout=30)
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
# def load_sentio_api_sources():
#     """
#     Load data from Sentio API endpoints and save to CSV cache.
#     """
#     import os
#     API_KEY = os.getenv('SENTIO_API_KEY')
#     sentio_endpoint = "https://endpoint.sentio.xyz/swell-network/hwhype_999/account_latest_endpoint"
#     try:
#         sentio_df = fetch_sentio_paginated_to_df(
#             sentio_endpoint,
#             API_KEY,
#             page_size=1000, # Adjust as needed
#             max_pages=None, # Fetch all pages
#             sanitize_output=True,
#             strict_sanitization=False
#         )
#         if sentio_df.is_empty():
#             logger.warning("Sentio API returned empty df, not updating data")
#         else:
#             # Save to CSV cache
#             output_path = "services/bonus/multiplier_sources/sentio.csv"
#             sentio_df.write_csv(output_path)
#             logger.info(f"Saved {len(sentio_df)} records to {output_path}")
#     except Exception as e:
#         logger.error(f"Error loading Sentio API sources: {e}")

# Example usage
# if __name__ == "__main__":
#     load_sentio_api_sources()
