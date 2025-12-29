from hyperlend_config import DECIMAL_PRECISION
from typing import Dict
import polars as pl

HyperLendPoints: pl.Schema = pl.Schema(
    {
        "start": pl.Datetime(time_unit="ms"),
        "end": pl.Datetime(time_unit="ms"),
        "totalPoints": pl.Decimal(None, DECIMAL_PRECISION),
        "referralPoints": pl.Decimal(None, DECIMAL_PRECISION),
        "address": pl.String,
        "rewards": pl.Decimal(None, DECIMAL_PRECISION),
        "rank": pl.Int64,
        "lastTimestamp": pl.Datetime(time_unit="ms"),
        "tvl_in_usd": pl.Decimal(None, DECIMAL_PRECISION),
    }
)
