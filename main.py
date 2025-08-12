from math import log
from loguru import logger
import polars as pl

from cache.proxy import get_account_endpoint_data


logger.info("henlo there")

CACHE_DIR = "cache/data"
REFRESH = True # Set to True to force refresh and fetch new data

hwhype_df = get_account_endpoint_data("hwhype_999", refresh=REFRESH, cache_dir=CACHE_DIR)
hwhlp_df = get_account_endpoint_data("hwhlp_999", refresh=REFRESH, cache_dir=CACHE_DIR)

logger.info(f"Loaded hwhype_df with {len(hwhype_df)} rows")
logger.info(hwhlp_df.head())
