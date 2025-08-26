
import json
import time
from loguru import logger
from pathlib import Path

import requests

from utils.rate_limiter import RateLimiter


hyperscan_rate_limiter = RateLimiter(max_requests_per_second=10)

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

