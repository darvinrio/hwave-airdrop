from loguru import logger
import polars as pl


def log_stats(total_hwhype_hist_df: pl.DataFrame):

    eligible_df = total_hwhype_hist_df.group_by("wallet_address").agg(
        pl.col("eligible").cast(pl.Boolean).all().alias("hwhype_bonus_eligibility")
    )
    eligible_stats_df = eligible_df.group_by("hwhype_bonus_eligibility").agg(
        pl.count("wallet_address").alias("num_wallets")
    )
    logger.info(f"eligible_stats_df: {eligible_stats_df}")

    zero_df = total_hwhype_hist_df.filter(
        pl.col("total_latest_balance_scaled_snapshot") == 0
    )
    zero_stats_df = zero_df.select(
        pl.col("wallet_address").n_unique().alias("num_wallets_zero_snapshot")
    )
    logger.info(f"zero_stats_df: {zero_stats_df}")


def compare(total_hwhype_hist_df: pl.DataFrame):

    export_df = (
        pl.read_csv("export/final_distributed_summary.csv", infer_schema_length=0)
        .filter(pl.col("hwhype_bonus_eligibility") == "true")
        .select("wallet_address")
    )
    eligible_df = (
        total_hwhype_hist_df.group_by("wallet_address")
        .agg(
            pl.col("eligible").cast(pl.Boolean).all().alias("hwhype_bonus_eligibility")
        )
        .filter(pl.col("hwhype_bonus_eligibility") == True)
        .select("wallet_address")
    )

    missn_df = eligible_df.join(export_df, on="wallet_address", how="anti")
    logger.info(f"missn_df: {missn_df}")
