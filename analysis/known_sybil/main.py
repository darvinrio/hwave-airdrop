from loguru import logger
from numpy import diff
import polars as pl
import altair as alt

known_df: pl.DataFrame = pl.concat(
    [
        pl.scan_csv("sources/csv/sybil/dune_eth.csv"),
        pl.scan_csv("sources/csv/sybil/sentio_hyperevm.csv"),
        # pl.scan_csv("analysis/known_sybil/random.csv")
    ]
)
# cols :
# wallet_address,reason


pre_dist_df = pl.scan_csv(
    "analysis/known_sybil/pre_sybil_final_distributed_summary.csv",
    infer_schema_length=0,
)
post_dist_df = pl.scan_csv(
    "analysis/known_sybil/post_sybil_final_distributed_summary.csv",
    infer_schema_length=0,
)
# cols :
# wallet_address,is_sybil,sybil_reason,yt_defi_wave,defi_wave,bonus_eligible_defi_wave,referrer_address,referral_code,own_referral_code,total_referred_wave,total_referred_count,referral_bonus_wave,referral_code_bonus_wave,referral_rank,community_multiplier,metadata_ids,community_bonus_wave,total_wave,hwhype_bonus_eligibility,eligible_hype_invariant,defi_hwave_wei,hwhype_bonus_hwave_wei,referral_bonus_hwave_wei,total_hwave_wei


sybil_df = pre_dist_df.join(
    known_df,
    on=pl.col("wallet_address").str.to_lowercase(),
    how="inner",
)
# sybil_df.collect().write_csv("t.csv")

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
        pl.col("referral_rank").cast(pl.Int64).min().alias("min_referral_rank"),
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

logger.info(
    f"pre sybil count: {pre_dist_df.select(pl.col('wallet_address').n_unique()).collect().item()}"
)
logger.info(
    f"post sybil count: {post_dist_df.select(pl.col('wallet_address').n_unique()).collect().item()}"
)
logger.info(
    f"known sybil count: {sybil_df.select(pl.col('wallet_address').n_unique()).collect().item()}"
)

diff_df = pre_dist_df.join(
    post_dist_df,
    on="wallet_address",
    how="inner",
    suffix="_post",
)

diff_df = (
    diff_df.select(
        pl.col("wallet_address"),
        pl.col("own_referral_code"),
        pl.col("is_sybil_post").alias("is_sybil"),
        pl.col("defi_hwave_wei").alias("defi_hwave_wei_pre"),
        pl.col("defi_hwave_wei_post"),
        pl.col("hwhype_bonus_hwave_wei").alias("hwhype_bonus_hwave_wei_pre"),
        pl.col("hwhype_bonus_hwave_wei_post"),
        pl.col("referral_bonus_hwave_wei").alias("referral_bonus_hwave_wei_pre"),
        pl.col("referral_bonus_hwave_wei_post"),
        pl.col("total_hwave_wei").alias("total_hwave_wei_pre"),
        pl.col("total_hwave_wei_post"),
    )
    .cast(
        {
            "defi_hwave_wei_pre": pl.Decimal(None, 0),
            "defi_hwave_wei_post": pl.Decimal(None, 0),
            "hwhype_bonus_hwave_wei_pre": pl.Decimal(None, 0),
            "hwhype_bonus_hwave_wei_post": pl.Decimal(None, 0),
            "referral_bonus_hwave_wei_pre": pl.Decimal(None, 0),
            "referral_bonus_hwave_wei_post": pl.Decimal(None, 0),
            "total_hwave_wei_pre": pl.Decimal(None, 0),
            "total_hwave_wei_post": pl.Decimal(None, 0),
        }
    )
    .with_columns(
        (pl.col("defi_hwave_wei_post") - pl.col("defi_hwave_wei_pre")).alias(
            "defi_hwave_wei_diff"
        ),
        (
            pl.col("hwhype_bonus_hwave_wei_post") - pl.col("hwhype_bonus_hwave_wei_pre")
        ).alias("hwhype_bonus_hwave_wei_diff"),
        (
            pl.col("referral_bonus_hwave_wei_post")
            - pl.col("referral_bonus_hwave_wei_pre")
        ).alias("referral_bonus_hwave_wei_diff"),
        (pl.col("total_hwave_wei_post") - pl.col("total_hwave_wei_pre")).alias(
            "total_hwave_wei_diff"
        ),
    )
    .select(
        pl.col("wallet_address"),
        pl.col("own_referral_code"),
        pl.col("is_sybil"),
        (pl.col("defi_hwave_wei_diff") / pl.lit(10**18)).alias("defi_hwave_diff"),
        (pl.col("hwhype_bonus_hwave_wei_diff") / pl.lit(10**18)).alias(
            "hwhype_bonus_hwave_diff"
        ),
        (pl.col("referral_bonus_hwave_wei_diff") / pl.lit(10**18)).alias(
            "referral_bonus_hwave_diff"
        ),
        (pl.col("total_hwave_wei_diff") / pl.lit(10**18)).alias("total_hwave_diff"),
    )
    .sort("total_hwave_diff")
    .collect()
)
diff_df.write_csv("analysis/known_sybil/sybil_diff.csv")

chart_df = diff_df.select(
    pl.col("wallet_address"),
    pl.col("total_hwave_diff"),
    pl.when(pl.col("is_sybil") == True)
    .then(pl.lit("Sybil"))
    .otherwise(pl.lit("Not Sybil"))
    .alias("is_sybil"),
).cast(
    {
        "total_hwave_diff": pl.Float64,
    }
)


bins = 100
diff_dist_chart = (
    alt.Chart(chart_df)
    .mark_bar()
    .encode(
        x=alt.X(
            "total_hwave_diff:Q",
            title="Total HWAVE Difference (Wei)",
            bin=alt.Bin(maxbins=bins),
        ),
        y=alt.Y("count()", title="Count", scale=alt.Scale(type="log")),
        # color=alt.Color("is_sybil:N", title="Is Sybil"),
        tooltip=[
            "count()",
            alt.Tooltip(
                "total_hwave_diff:Q",
                bin=alt.Bin(maxbins=bins),
                title="HWAVE Difference (Wei)",
            ),
        ],
    )
).properties(
    width=800,
    height=400,
    title=alt.Title(text="HWAVE Distribution Difference After Sybil Removal"),
)

top_diff_chart = (
    alt.Chart(chart_df.filter(pl.col("total_hwave_diff").abs() >= 500))
    .mark_bar()
    .encode(
        x=alt.X("wallet_address:N", title="Wallet", sort="-y"),
        y=alt.Y("total_hwave_diff:Q", title="Total HWAVE Difference (Wei)"),
        color=alt.Color("is_sybil:N", title="Is Sybil"),
        tooltip=["wallet_address", "total_hwave_diff", "is_sybil"],
    )
).properties(
    width=800,
    height=400,
    title=alt.Title(text="HWAVE Distribution Difference After Sybil Removal"),
)

chart = alt.vconcat(diff_dist_chart, top_diff_chart).resolve_axis(
    x="independent", y="independent"
)

chart.save("analysis/known_sybil/sybil_diff.html")
