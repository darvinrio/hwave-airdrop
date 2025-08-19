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


def fetch_hyperwave_referrals_paginated_to_df(
    endpoint_url: str,
    page_size: int = 1000,
    max_pages: Optional[int] = None,
    retries: int = 3,
    backoff: Union[int, List[int]] = 3,
    sanitize_output: bool = True,
    strict_sanitization: bool = False,
) -> pl.DataFrame:
    """
    Fetch paginated data from Hyperwave referral API endpoint and return a DataFrame.

    Args
    ----
    endpoint_url : str
        The Hyperwave API endpoint URL (without pagination params).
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
        DataFrame with referrer_address and referred_address columns (flattened).
    """

    # Normalize backoff
    if isinstance(backoff, int):
        backoff = [backoff] * (retries - 1)

    all_rows = []
    page = 1
    page_count = 0
    referral_entry_count = 0

    while True:
        # Check if we've hit max pages limit
        if max_pages and page_count >= max_pages:
            logger.error(f"Reached maximum pages limit ({max_pages})")
            break

        # Build URL with pagination params
        params = {
            "page": str(page),
            "page_size": str(page_size),
        }

        url_with_params = f"{endpoint_url}?" + "&".join(
            [f"{k}={v}" for k, v in params.items()]
        )

        # Headers for the request
        headers = {"Content-Type": "application/json"}

        page_data = _fetch_single_page(url_with_params, headers, retries, backoff, page)

        if not page_data:
            logger.error(f"Failed to fetch page {page}")
            break

        # Extract referrals from nested response
        try:
            if page_data.get("code") != 0:
                logger.error(
                    f"API returned error code: {page_data.get('code')}, message: {page_data.get('message')}"
                )
                break

            data = page_data.get("data", {})
            referrals = data.get("referrals", [])
            total_items = data.get("total_items", 0)

            if not referrals:
                logger.debug("No more referrals returned, ending pagination")
                break

            # Flatten referrals data
            flattened_rows = []
            for referral in referrals:
                referral_entry_count += 1
                referrer_address = referral.get("referrer_address")
                referral_code = referral.get("code")
                referred_addresses = referral.get("referred_addresses", [])
                points = referral.get("points")

                # If no referred addresses, create a single row with null referred_address
                if not referred_addresses:
                    flattened_rows.append(
                        {
                            "referrer_address": referrer_address,
                            "referral_code": referral_code,
                            "referred_address": None,  # Use None for null values
                            "points": points,
                        }
                    )
                else:
                    # Create a row for each referred address
                    for referred_address in referred_addresses:
                        flattened_rows.append(
                            {
                                "referrer_address": referrer_address,
                                "referral_code": referral_code,
                                "referred_address": referred_address,
                                "points": points,
                            }
                        )

            all_rows.extend(flattened_rows)
            page_count += 1

            logger.debug(
                f"Fetched page {page_count} with {len(referrals)} referrals, "
                f"{len(flattened_rows)} flattened rows (total: {len(all_rows)})"
            )

            # Check if we've got all data
            if referral_entry_count >= total_items:
                logger.info(f"Fetched all {total_items} items")
                break

            # Move to next page
            page += 1

        except Exception as e:
            logger.error(f"Error processing page {page}: {e}")
            break

    if not all_rows:
        logger.warning("No data retrieved from Hyperwave API")
        return pl.DataFrame(
            schema={
                "referrer_address": pl.String,
                "referral_code": pl.String,
                "referred_address": pl.String,  # This will allow nulls
                "points": pl.Float64,
            }
        )

    # Convert to DataFrame
    try:
        df = pl.DataFrame(all_rows)

        # Apply address checksum to both address columns, handling nulls
        df = df.with_columns(
            [
                pl.col("referrer_address").map_elements(
                    safe_checksum_address, return_dtype=pl.String
                ),
                pl.col("referred_address").map_elements(
                    lambda x: safe_checksum_address(x) if x is not None else None,
                    return_dtype=pl.String,
                ),
            ]
        )

        return df

    except Exception as e:
        logger.error(f"Error converting data to DataFrame: {e}")
        logger.debug(traceback.format_exc())
        return pl.DataFrame(
            schema={
                "referrer_address": pl.String,
                "referral_code": pl.String,
                "referred_address": pl.String,
                "points": pl.Float64,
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
            return None

    return None


# Integration with your existing load_api_sources pattern
def load_hyperwave_api_sources():
    """
    Load data from Hyperwave referral API endpoint and save to CSV cache.
    """
    hyperwave_endpoint = "https://referral-service-api.hyperwavefi.xyz/api/v1/internal/referral/leaderboard"

    try:
        hyperwave_df = fetch_hyperwave_referrals_paginated_to_df(
            hyperwave_endpoint,
            page_size=1000,  # Adjust as needed
            max_pages=None,  # Fetch all pages
            sanitize_output=True,
            strict_sanitization=False,
        )

        if hyperwave_df.is_empty():
            logger.warning("Hyperwave API returned empty df, not updating data")
        else:
            # Save to CSV cache
            output_path = "services/bonus/multiplier_sources/hyperwave_referrals.csv"
            hyperwave_df.write_csv(output_path)
            logger.info(f"Saved {len(hyperwave_df)} records to {output_path}")

    except Exception as e:
        logger.error(f"Error loading Hyperwave API sources: {e}")


# Example usage
if __name__ == "__main__":
    load_hyperwave_api_sources()
