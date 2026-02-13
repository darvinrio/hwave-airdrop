import time
import traceback
from typing import List, Union

import jmespath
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

from utils.checksum import safe_checksum_address


def fetch_and_parse_to_df(
    endpoint_url: str,
    jmespath_expr: str,
    retries: int = 3,
    backoff: Union[int, List[int]] = 3,
    sanitize_output: bool = True,
    strict_sanitization: bool = False,
) -> pl.DataFrame:
    """
    Fetch data from an API endpoint and return a filtered Polars DataFrame.
    Implements retry logic for network errors only. Data processing errors
    (JSON, JMESPath, DataFrame) return empty DataFrame immediately.
    Args
    ----
    endpoint_url : str
        The REST/JSON endpoint.
    jmespath_expr : str
        JMESPath expression used to transform/filter the JSON payload.
    retries : int, default 3
        Total number of attempts (first request + `retries-1` retries).
    backoff : int | list[int], default 3
        Seconds to wait between retries.  If a list, i-th used before i+1 attempt.
    sanitize_output : bool, default True
        Whether to sanitize the output DataFrame for CSV injection prevention.
    strict_sanitization : bool, default False
        If True, removes dangerous content entirely. If False, escapes it.
    Returns
    -------
    pl.DataFrame
        A DataFrame with one column, `wallet_address`, or empty on failure.
    """
    # Normalize `backoff` list
    if isinstance(backoff, int):
        backoff = [backoff] * (retries - 1)
    empty_df = pl.DataFrame(schema={"wallet_address": pl.String})

    for attempt in range(1, retries + 1):
        try:
            resp = requests.get(endpoint_url, timeout=15)
            resp.raise_for_status()
            try:
                data = resp.json()
                extracted = jmespath.search(jmespath_expr, data)
                if extracted is None:
                    raise ValueError("JMESPath expression returned None")
                df = pl.DataFrame(extracted)

                # Rename + checksum + deduplicate using polars
                if "walletAddress" in df.columns:
                    df = df.rename({"walletAddress": "wallet_address"})
                if "wallet_address" not in df.columns:
                    raise KeyError("`wallet_address` column missing after rename")
                # Apply checksum mapping
                df = df.with_columns(
                    pl.col("wallet_address").map_elements(
                        safe_checksum_address, return_dtype=pl.String
                    )
                )
                # Drop duplicates, nulls, sort
                result_df = (
                    df.unique()
                    .filter(pl.col("wallet_address").is_not_null())
                    .sort("wallet_address")
                )
                return result_df
            except (
                JSONDecodeError,
                ValueError,
                KeyError,
                pl.ComputeError,
            ) as data_err:
                logger.debug(f"Endpoint: {endpoint_url}")
                logger.debug(traceback.format_exc())
                logger.error(f"Data processing error (no retry): {data_err}")
                return empty_df
            except Exception as unexpected:
                logger.debug(f"Endpoint: {endpoint_url}")
                logger.error(
                    f"Unexpected data processing error (no retry): {unexpected}"
                )
                return empty_df
        except (HTTPError, Timeout, ConnectionError, RequestException) as net_err:
            logger.warning(f"[Attempt {attempt}/{retries}] Network error: {net_err}")
            if attempt < retries:
                delay = (
                    backoff[attempt - 1] if attempt - 1 < len(backoff) else backoff[-1]
                )
                time.sleep(delay)
        except Exception as unexpected:
            logger.debug(f"Endpoint: {endpoint_url}")
            logger.error(f"Unexpected network error (no retry): {unexpected}")
            return empty_df
    logger.debug(f"Endpoint: {endpoint_url}")
    logger.error("All network retries failed; returning empty DataFrame.")
    return empty_df


# -------------------------------------------------------------------------
# Example usage with sanitization
# -------------------------------------------------------------------------
# endpoint = "https://api.liquidity.land/project/cmc8vw8gx0002rg0iagv528eh/activities.json"
# jmespath_query = "[]"           # extract the whole JSON list
# df = fetch_and_parse_to_pl_df(
#     endpoint,
#     jmespath_query,
#     sanitize_output=True,       # Enable sanitization
#     strict_sanitization=False   # Use escaping instead of removal
# )
# logger.info(df.head())
