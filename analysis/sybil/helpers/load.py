import polars as pl

from cache.proxy import get_account_endpoint_data


def load_hist_data():

    hwhype_hist_df = get_account_endpoint_data("hwhype_999", historical=True)
    hwhlp_hist_df = get_account_endpoint_data("hwhlp_999", historical=True)
    hwusd_hist_df = get_account_endpoint_data("hwusd_999", historical=True)
    hist_df = (
        pl.concat([hwhype_hist_df, hwhlp_hist_df, hwusd_hist_df])
        .select(
            "wallet_address",
            "protocol_id",
            "sub_protocol_id",
            "date",
            "points",
            "latest_balance",
            "latest_usd_balance",
        )
        .with_columns(
            [
                pl.col("points")
                .str.extract(r'"point_id":"wave","points":"([^"]*)"')
                .cast(pl.Float64)
                .fill_null(0.0)
                .alias("wave"),
            ]
        )
        .drop("points")
        .filter(pl.col("wave") > 0)
        .cast(
            {
                "date": pl.Datetime,
                "latest_balance": pl.Float64,
                "latest_usd_balance": pl.Float64,
            }
        )
        .with_columns(
            (pl.col("protocol_id") + ":" + pl.col("sub_protocol_id")).alias(
                "protocol_sub_protocol"
            )
        )
    )

    return hist_df


def pivot_data(df: pl.DataFrame) -> pl.DataFrame:
    """Pivot data to have dates as columns and wave points as values."""
    df = df.pivot(
        on=["date", "protocol_sub_protocol"],
        index=["wallet_address"],
        values="wave",
    ).fill_null(0)
    # logger.info(df.head())
    return df


if __name__ == "__main__":
    hist_df = load_hist_data()
    pivoted_df = pivot_data(hist_df)
    # pivoted_df.write_csv("analysis/sybil/data/hwave_airdrop_2024_09_26.csv")
