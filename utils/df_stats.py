import polars as pl
from loguru import logger

from utils.millify import fmt_number


def log_rows(df: pl.DataFrame, name: str):
    """
    Log the number of rows in a DataFrame.
    """
    logger.info(f"Total rows in {name}: {df.height}")


def log_summarize_metrics(df: pl.DataFrame, metrics: list):
    """
    Summarize specified metrics from a DataFrame.
    """
    summary_df = pl.DataFrame(
        {
            "metric": metrics,
            "total": [df.select(metric).sum().item() for metric in metrics],
        }
    ).with_columns(
        pl.col("total")
        .map_elements(fmt_number, return_dtype=pl.String)
        .alias("fmt_number")
    )

    logger.info(f"Post Community Bonus\n{summary_df}")
