from decimal import Decimal
import polars as pl
from loguru import logger
from archive.s2.s2_config import DECIMAL_PRECISION, PENDLE_TREASURY_ADDRESS
from utils.millify import fmt_number


def process_pendle_yt_cut(df: pl.DataFrame) -> pl.DataFrame:
    """
    Apply Pendle YT Cut to the DataFrame.
    This function filters the DataFrame for Pendle YT protocols, applies a 5% cut to the wave values,
    and adds a row for the Pendle multisig with the total cut amount.
    Args:
        df (pl.DataFrame): Input DataFrame containing wallet addresses, protocol IDs, and wave values.
    Returns:
        pl.DataFrame: Processed DataFrame with the Pendle YT Cut applied and an additional row for the Pendle multisig.
    """

    protocols = df.select("protocol_id").unique().to_series()
    protocols = protocols.filter(protocols.str.contains("pendleyt")).to_list()
    logger.info(f"Processing Pendle YT Cut for protocols: {protocols}")

    out_df = df.with_columns(
        pl.when(pl.col("protocol_id").is_in(protocols))
        .then(pl.col("wave") * 0.95)
        .otherwise(pl.col("wave"))
        .cast(pl.Decimal(None, DECIMAL_PRECISION))
        .alias("wave"),
        # separate column for yt wavepoints
        pl.when(pl.col("protocol_id").is_in(protocols))
        .then(pl.col("wave") * 0.95)
        .otherwise(pl.lit(0))
        .cast(pl.Decimal(None, DECIMAL_PRECISION))
        .alias("yt_wave"),
    )

    pendles_cut = (
        df.filter(pl.col("protocol_id").is_in(protocols))
        .select("wave")
        .with_columns(
            ((pl.col("wave") * 0.05).cast(pl.Decimal(None, DECIMAL_PRECISION))).alias(
                "wave"
            )
        )
        .sum()
        .item()
    )
    logger.info(
        f"Pendle YT Cut applied. Points to Pendle Treasury {fmt_number(pendles_cut)} ({pendles_cut})"
    )

    # add row for with pendle multisig
    pendle_multisig_row = pl.DataFrame(
        {
            "wallet_address": [PENDLE_TREASURY_ADDRESS],
            "protocol_id": ["pendleyt_cut"],
            "wave": [pendles_cut],
        }
    )
    out_df = pl.concat([out_df, pendle_multisig_row], how="diagonal")

    return out_df


def export_pendle_csv(df: pl.DataFrame) -> None:
    """
    Export point data of Pendle LP and YT holders.
    """
    protocols = df.select("protocol_id").unique().to_series()
    protocols = protocols.filter(
        protocols.str.contains("pendleyt") | protocols.str.contains("pendlelp")
    ).to_list()
    logger.info(f"Exporting CSV Pendle Integrations: {protocols}")

    filtered_df = df.filter(pl.col("protocol_id").is_in(protocols)).select(
        "wallet_address", "protocol_id", "sub_protocol_id", "wave"
    )
    filtered_df.sort("wallet_address", "protocol_id", "sub_protocol_id").write_csv(
        "export/pendle_points.csv"
    )


if __name__ == "__main__":
    # Example usage
    sample_data = {
        "wallet_address": ["0x123", "0x456", "0x789"],
        "protocol_id": ["pendleyt1", "pendleyt2", "pendlelp1"],
        "wave": [100.0, 200.0, 500.0],
    }
    df = pl.DataFrame(
        sample_data, schema_overrides={"wave": pl.Decimal(None, DECIMAL_PRECISION)}
    )
    processed_df = process_pendle_yt_cut(df)
    print(processed_df)
