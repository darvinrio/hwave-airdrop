from loguru import logger
import polars as pl


def destruct_points(df: pl.DataFrame) -> pl.DataFrame:
    """
    Destructs the points in the DataFrame into separate columns for each point type.
    This function extracts specific point types from the 'points' column and creates
    new columns for each type, summing them up by 'wallet_address'.
    Args:
        df (pl.DataFrame): Input DataFrame containing points data.

    Returns:
        pl.DataFrame: DataFrame with destructed points.
    """
    logger.info("Destructing points from DataFrame...")
    des_df = df.with_columns(
        [
            # Extract hype_invariant points
            pl.col("points")
            .str.extract(r'"point_id":"hype_invariant","points":"([^"]*)"')
            .cast(pl.Float64, strict=False)
            .fill_null(0.0)
            .alias("hype_invariant"),
            # Extract hwhlp invariant points
            pl.col("points")
            .str.extract(r'"point_id":"invariant","points":"([^"]*)"')
            .cast(pl.Float64, strict=False)
            .fill_null(0.0)
            .alias("hwhlp_invariant"),
            # Extract wave points
            pl.col("points")
            .str.extract(r'"point_id":"wave","points":"([^"]*)"')
            .cast(pl.Float64, strict=False)
            .fill_null(0.0)
            .alias("wave"),
        ]
    ).drop("points")

    des_df = des_df.select(
        [
            "wallet_address",
            "base_asset",
            "protocol_id",
            "sub_protocol_id",
            "hype_invariant",
            "hwhlp_invariant",
            "wave",
        ]
    )

    # group by wallet_address and sum the points to remove protocol and sub_protocol
    des_df = des_df.group_by(["wallet_address"]).agg(
        [
            pl.col("hype_invariant").sum().alias("hype_invariant"),
            pl.col("hwhlp_invariant").sum().alias("hwhlp_invariant"),
            pl.col("wave").sum().alias("defi_wave"),
        ]
    )

    return des_df
