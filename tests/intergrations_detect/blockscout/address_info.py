
import json
import time
from loguru import logger
from pathlib import Path

import requests

from utils.rate_limiter import RateLimiter


hyperscan_rate_limiter = RateLimiter(max_requests_per_second=10)

def get_blockscout_endpoint_address_info(
    address: str, blockscout_url: str, folder: str
):
    """
    Fetch address information from Hyperscan API with exponential backoff retries
    """

    # Only required header for JSON response
    headers = {
        "accept": "application/json",
    }

    max_retries = 3
    base_delay = 1  # Start with 1 second delay

    for attempt in range(max_retries + 1):
        try:
            # Apply rate limiting before making the request
            hyperscan_rate_limiter.wait_if_needed()

            # Make the API request
            url = f"https://{blockscout_url}/api/v2/addresses/{address}"
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            # Parse JSON response
            data = response.json()

            # Store in cache/{folder}/<address>.json
            cache_dir = Path(f"cache/{folder}")
            cache_dir.mkdir(parents=True, exist_ok=True)
            cache_file = cache_dir / f"{address}.json"
            with open(cache_file, "w") as f:
                json.dump(data, f, indent=2)

            # logger.info(f"Fetched and cached address info for {address}")
            return data
        except requests.exceptions.RequestException as e:
            # Don't retry on 404 errors
            if (
                hasattr(e, "response")
                and e.response is not None
                and e.response.status_code == 404
            ):
                logger.error(f"Address {address} not found (404), skipping: {e}")
                return None

            if attempt < max_retries:
                delay = base_delay * (2**attempt)  # Exponential backoff
                logger.warning(
                    f"Request failed for {address} (attempt {attempt + 1}/{max_retries + 1}), retrying in {delay}s: {e}"
                )
                time.sleep(delay)
            else:
                logger.error(
                    f"Failed to fetch address info for {address} after {max_retries + 1} attempts: {e}"
                )
                return None
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response for {address}: {e}")
            return None
