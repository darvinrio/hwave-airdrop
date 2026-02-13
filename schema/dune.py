import polars as pl

HWAVE_CLAIMS_RESULT_SCHEMA = pl.Schema(
    {
        "account": pl.String,
        "amount": pl.String,
        "evt_block_time": pl.String,
        "evt_tx_hash": pl.String,
    }
)

DUNE_TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M:%S%.3f UTC"
