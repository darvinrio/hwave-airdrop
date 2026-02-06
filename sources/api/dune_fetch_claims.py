from dune_client.client import DuneClient
import polars as pl

HWAVE_CLAIMS_RESULT_SCHEMA = pl.Schema(
    {
        "account": pl.String,
        "amount": pl.String,
        "evt_block_time": pl.String,
        "evt_tx_hash": pl.String,
    }
)


def fetch_hwave_claims(DUNE_API_KEY: str) -> pl.DataFrame:
    dune = DuneClient(DUNE_API_KEY)
    query_result = dune.get_latest_result(6661918)
    # https://dune.com/queries/6661918
    df = pl.DataFrame(
        query_result.result.rows, schema_overrides=HWAVE_CLAIMS_RESULT_SCHEMA
    )
    df = df.with_columns(
        pl.col("evt_block_time")
        .str.to_datetime("%Y-%m-%d %H:%M:%S%.3f UTC")
        .cast(pl.Datetime),
        pl.col("amount").cast(pl.Decimal(None, 0)),
    )
    return df


if __name__ == "__main__":
    df = fetch_hwave_claims()
    print(df)
    df.write_csv("hwave_claims.csv")
