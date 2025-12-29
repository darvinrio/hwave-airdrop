from typing import Dict
import polars as pl

HyperLendPoints: pl.Schema = pl.Schema({
    "start": pl.Datetime(time_unit="ms"),
    "end": pl.Datetime(time_unit="ms"),
    "totalPoints": pl.Float64,
    "referralPoints": pl.Float64,
    "address": pl.String,
    "rewards": pl.Float64,
    "rank": pl.Int64,
    "lastTimestamp": pl.Datetime(time_unit="ms"),
    "tvl_in_usd": pl.Float64,
})