import sys
from loguru import logger
import polars as pl
from cache.proxy import get_lazy_account_endpoint_data
from calc.filter import filter_blacklisted_addresses_lazy
from cache.proxy import get_hyperlend_points_data
from hyperlend_config import (
    CACHE_DIR,
    REFRESH,
    ENABLE_DEBUG,
    HWHYPE_VAULT_ADDRESS,
)


logger.remove()
if ENABLE_DEBUG:
    logger.add(sys.stderr, level="DEBUG")
else:
    logger.add(sys.stderr, level="INFO")
logger.add("logs/main.log", rotation="1 MB", retention="7 days", level="INFO")
logger.info("HWAVE Airdrop")

if REFRESH:
    logger.info("Refreshing data...")
else:
    logger.warning("Using cached data...")

# get hyperlend points
points_df: pl.LazyFrame = get_hyperlend_points_data(
    [HWHYPE_VAULT_ADDRESS], refresh=False
)

# get hwhype historical data
hwhype_df = get_lazy_account_endpoint_data(
    "hwhype_999", historical=True, refresh=REFRESH, cache_dir=CACHE_DIR
)

# filter blacklisted addresses
post_bl_hwhype_df = filter_blacklisted_addresses_lazy(hwhype_df)

logger.info(f"Points DataFrame:\n{points_df.collect()}")