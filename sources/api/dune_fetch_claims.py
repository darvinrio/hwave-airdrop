from dune_client.client import DuneClient
import polars as pl

from schema.dune import HWAVE_CLAIMS_RESULT_SCHEMA, DUNE_TIMESTAMP_FORMAT


def fetch_hwave_claims(DUNE_API_KEY: str) -> pl.DataFrame:
    dune = DuneClient(DUNE_API_KEY)
    query_result = dune.get_latest_result(6661918)
    # https://dune.com/queries/6661918
    result = query_result.result
    if result is None:
        raise ValueError("Query result is None")
    rows = result.rows
    df = pl.DataFrame(rows, schema_overrides=HWAVE_CLAIMS_RESULT_SCHEMA)
    df = df.with_columns(
        pl.col("evt_block_time")
        .str.to_datetime("%Y-%m-%d %H:%M:%S%.3f UTC")
        .cast(pl.Datetime),
        pl.col("amount").cast(pl.Decimal(None, 0)),
    )
    return df


def fetch_dune_query_result(
    DUNE_API_KEY: str,
    query_id: int,
    schema_overrides: pl.Schema | None = None,
    timestamp_cols: list[str] | None = None,
) -> pl.LazyFrame:
    dune = DuneClient(DUNE_API_KEY)
    query_result = dune.get_latest_result(query_id)
    result = query_result.result
    if result is None:
        raise ValueError("Query result is None")
    rows = result.rows
    df = pl.LazyFrame(rows, infer_schema_length=0, schema_overrides=schema_overrides)
    if timestamp_cols is not None:
        date_changes = [
            pl.col(col).str.to_datetime(DUNE_TIMESTAMP_FORMAT).cast(pl.Datetime)
            for col in timestamp_cols
        ]
        df = df.with_columns(date_changes)
    return df


if __name__ == "__main__":
    import os

    _dune_key = os.getenv("DUNE_API_KEY")
    if _dune_key is None:
        raise ValueError("DUNE_API_KEY not found in environment variables")
    DUNE_API_KEY: str = _dune_key
    df = fetch_dune_query_result(DUNE_API_KEY, 6661918, HWAVE_CLAIMS_RESULT_SCHEMA)
    print(df)
    df.collect().write_csv("hwave_claims.csv")
