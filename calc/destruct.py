from click import group
from loguru import logger
import polars as pl

from config import DECIMAL_PRECISION


def destruct_points(df: pl.DataFrame, historical: bool = False) -> pl.DataFrame:
    """
    Destructs the points in the DataFrame into separate columns for each point type.
    This function extracts specific point types from the 'points' column and creates
    new columns for each type, summing them up by 'wallet_address'.
    Args:
        df (pl.DataFrame): Input DataFrame containing points data.
        historical (bool): If True, includes 'date' in the output DataFrame.

    Returns:
        pl.DataFrame: DataFrame with destructed points.
    """
    des_df = df.with_columns(
        [
            # Extract hype_invariant points
            pl.col("points")
            .str.extract(r'"point_id":"hype_invariant","points":"([^"]*)"')
            .cast(pl.Decimal(None, DECIMAL_PRECISION))
            .fill_null(0.0)
            .alias("hype_invariant"),
            # Extract hwhlp invariant points
            pl.col("points")
            .str.extract(r'"point_id":"invariant","points":"([^"]*)"')
            .cast(pl.Decimal(None, DECIMAL_PRECISION))
            .fill_null(0.0)
            .alias("hwhlp_invariant"),
            # Extract wave points
            pl.col("points")
            .str.extract(r'"point_id":"wave","points":"([^"]*)"')
            .cast(pl.Decimal(None, DECIMAL_PRECISION))
            .fill_null(0.0)
            .alias("wave"),
        ]
    ).drop("points")

    select_columns = [
        "wallet_address",
        "base_asset",
        "protocol_id",
        "sub_protocol_id",
        "hype_invariant",
        "hwhlp_invariant",
        "wave",
    ]
    if historical:
        select_columns.append("date")

    des_df = des_df.select(select_columns)

    group_by_columns = ["wallet_address"]
    if historical:
        group_by_columns.append("date")

    # group by wallet_address and sum the points to remove protocol and sub_protocol
    des_df = des_df.group_by(group_by_columns).agg(
        [
            pl.col("hype_invariant").sum().alias("hype_invariant"),
            pl.col("hwhlp_invariant").sum().alias("hwhlp_invariant"),
            pl.col("wave").sum().alias("defi_wave"),
        ]
    )

    if historical:
        des_df = des_df.with_columns(
            pl.col("date").str.to_datetime().dt.replace_time_zone(None)
        )

    return des_df
