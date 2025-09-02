from loguru import logger
import polars as pl

known_df: pl.DataFrame = pl.concat(
    [
        pl.scan_csv("sources/csv/sybil/dune_eth.csv"),
        pl.scan_csv("sources/csv/sybil/sentio_hyperevm.csv"),
        # pl.scan_csv("analysis/known_sybil/random.csv")
    ]
)
# cols :
# wallet_address,reason


dist_df = pl.scan_csv(
    "analysis/known_sybil/pre_sybil_final_distributed_summary.csv",
    infer_schema_length=0,
)
# cols :
# wallet_address,defi_wave,referrer_address,referral_code,own_referral_code,total_referred_wave,total_referred_count,referral_bonus_wave,referral_code_bonus_wave,referral_rank,community_multiplier,metadata_ids,community_bonus_wave,total_wave,hwhype_bonus_eligibility,eligible_hype_invariant,defi_hwave_wei,hwhype_bonus_hwave_wei,referral_bonus_hwave_wei,total_hwave_wei


sybil_df = dist_df.join(
    known_df,
    on=pl.col("wallet_address").str.to_lowercase(),
    how="inner",
)

# logger.info(f"{sybil_df.head(5)}")

reason_agg_df = (
    sybil_df.group_by("reason")
    .agg(
        pl.col("defi_wave").cast(pl.Float64).sum().alias("total_defi_wave"),
        pl.col("community_bonus_wave")
        .cast(pl.Float64)
        .sum()
        .alias("total_community_bonus_wave"),
        pl.col("referral_bonus_wave")
        .cast(pl.Float64)
        .sum()
        .alias("total_referral_bonus_wave"),
        pl.col("referral_code_bonus_wave")
        .cast(pl.Float64)
        .sum()
        .alias("total_referral_code_bonus_wave"),
        # pl.col("metadata_id").unique().alias("metadata_ids"),
        pl.col("referral_code").unique().alias("referral_codes"),
        pl.col("referral_rank").min().alias("min_referral_rank"),
        pl.col("defi_hwave_wei")
        .cast(pl.Decimal(None, 0))
        .sum()
        .alias("total_defi_hwave_wei"),
        pl.col("hwhype_bonus_hwave_wei")
        .cast(pl.Decimal(None, 0))
        .sum()
        .alias("total_hwhype_bonus_hwave_wei"),
        pl.col("referral_bonus_hwave_wei")
        .cast(pl.Decimal(None, 0))
        .sum()
        .alias("total_referral_bonus_hwave_wei"),
        pl.col("total_hwave_wei")
        .cast(pl.Decimal(None, 0))
        .sum()
        .alias("total_hwave_wei"),
    )
    .with_columns(
        pl.col("referral_codes").list.sort().list.join(",").alias("referral_codes"),
        (pl.col("total_defi_hwave_wei") / pl.lit(10**18)).alias("total_defi_hwave"),
        (pl.col("total_hwhype_bonus_hwave_wei") / pl.lit(10**18)).alias(
            "total_hwhype_bonus_hwave"
        ),
        (pl.col("total_referral_bonus_hwave_wei") / pl.lit(10**18)).alias(
            "total_referral_bonus_hwave"
        ),
        (pl.col("total_hwave_wei") / pl.lit(10**18)).alias("total_hwave"),
    )
    .sort("total_hwave", descending=True)
)

reason_agg_df.collect().write_csv("analysis/known_sybil/known_sybil_reason_summary.csv")
