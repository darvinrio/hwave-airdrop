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

from utils.rate_limiter import RateLimiter

hyperscan_rate_limiter = RateLimiter(max_requests_per_second=10)


def fetch_hyperscan_contracts_paginated_to_df(
    page_size: int = 50,
    max_pages: Optional[int] = None,
    retries: int = 3,
    backoff: Union[int, List[int]] = 3,
    sanitize_output: bool = True,
    strict_sanitization: bool = False,
) -> pl.DataFrame:
    """
    Fetch paginated smart contract data from Hyperscan API and return a DataFrame.

    Args
    ----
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

    Returns
    -------
    pl.DataFrame
        DataFrame with smart contract information.
    """
    # Normalize backoff
    if isinstance(backoff, int):
        backoff = [backoff] * (retries - 1)

    all_rows = []
    smart_contract_id = None
    items_count = None
    page_count = 0

    while True:
        # Check if we've hit max pages limit
        if max_pages and page_count >= max_pages:
            logger.error(f"Reached maximum pages limit ({max_pages})")
            break

        # Build URL with pagination params
        base_url = "https://www.hyperscan.com/api/v2/smart-contracts"
        params = {}

        # Add pagination parameters if we have them
        if smart_contract_id is not None:
            params["smart_contract_id"] = str(smart_contract_id)
        if items_count is not None:
            params["items_count"] = str(items_count)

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
            for item in items:
                address_info = item.get("address", {})
                contract_hash = address_info.get("hash")

                if contract_hash:
                    processed_items.append(
                        {
                            "contract_address": contract_hash,
                            "contract_name": address_info.get("name"),
                            "is_contract": address_info.get("is_contract", False),
                            "is_scam": address_info.get("is_scam", False),
                            "is_verified": address_info.get("is_verified", False),
                            "ens_domain_name": address_info.get("ens_domain_name"),
                            "proxy_type": address_info.get("proxy_type"),
                            "certified": item.get("certified", False),
                            "coin_balance": item.get("coin_balance"),
                            "compiler_version": item.get("compiler_version"),
                            "has_constructor_args": item.get(
                                "has_constructor_args", False
                            ),
                            "language": item.get("language"),
                            "license_type": item.get("license_type"),
                            "market_cap": item.get("market_cap"),
                            "optimization_enabled": item.get(
                                "optimization_enabled", False
                            ),
                            "transactions_count": item.get("transactions_count"),
                            "verified_at": item.get("verified_at"),
                        }
                    )

            all_rows.extend(processed_items)
            page_count += 1
            logger.debug(
                f"Fetched page {page_count} with {len(items)} items (total: {len(all_rows)})"
            )

            # Update pagination parameters for next page
            if next_page_params:
                smart_contract_id = next_page_params.get("smart_contract_id")
                items_count = next_page_params.get("items_count")

                if smart_contract_id is None:
                    logger.debug(
                        "No smart_contract_id in next_page_params, ending pagination"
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
                "contract_address": pl.String,
                "contract_name": pl.String,
            }
        )

    # Convert to DataFrame
    try:
        df = pl.DataFrame(all_rows)

        if "contract_address" not in df.columns:
            logger.error("No 'contract_address' field found in processed data")
            return pl.DataFrame(
                schema={
                    "contract_address": pl.String,
                    "contract_name": pl.String,
                }
            )

        # Drop duplicates, nulls, sort
        result_df = (
            df.unique()
            .filter(pl.col("contract_address").is_not_null())
            .sort("contract_address")
        )

        logger.info(
            f"Successfully processed {len(result_df)} unique smart contracts from {page_count} pages"
        )

        return result_df

    except Exception as e:
        logger.error(f"Error converting data to DataFrame: {e}")
        logger.error(traceback.format_exc())
        return pl.DataFrame(
            schema={
                "contract_address": pl.String,
                "contract_name": pl.String,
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
    Fetch a single page with retry logic and rate limiting.
    """
    for attempt in range(1, retries + 1):
        try:
            # Apply rate limiting before making the request
            hyperscan_rate_limiter.wait_if_needed()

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


def load_hyperscan_contracts_api_sources():
    """
    Load smart contracts data from Hyperscan API endpoints and save to CSV cache.
    """
    try:
        hyperscan_contracts_df = fetch_hyperscan_contracts_paginated_to_df(
            page_size=50,  # Max allowed by Hyperscan
            max_pages=None,  # Fetch all pages
            sanitize_output=True,
            strict_sanitization=False,
        )

        if hyperscan_contracts_df.is_empty():
            logger.warning("Hyperscan API returned empty df, not updating data")
        else:
            # Save to CSV cache
            output_path = "cache/data/hyperscan_contracts.csv"
            hyperscan_contracts_df.write_csv(output_path)
            logger.info(f"Saved {len(hyperscan_contracts_df)} records to {output_path}")

    except Exception as e:
        logger.error(f"Error loading Hyperscan smart contracts API sources: {e}")
        logger.error(traceback.format_exc())


# Example usage
if __name__ == "__main__":
    load_hyperscan_contracts_api_sources()
