from loguru import logger
from cache.proxy import get_hyperlend_points_data
from hyperlend_config import HWHYPE_VAULT_ADDRESS
import polars as pl

points_df: pl.LazyFrame = get_hyperlend_points_data(
    [HWHYPE_VAULT_ADDRESS], refresh=False
)

logger.info(f"Points DataFrame:\n{points_df.collect()}")

