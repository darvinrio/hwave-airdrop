from datetime import datetime

import polars as pl
from loguru import logger

from analysis.pending.dune_schema import CLAIMERS_LAST_ACTIVE_SCHEMA
from cache.proxy import get_dune_query_result
from utils.millify import fmt_number

# export PYTHONPATH=$PYTHONPATH:$(pwd)

S1_END_DATE = datetime(2025, 8, 29)
S2_END_DATE = datetime(2025, 11, 21)

df = get_dune_query_result(
    query_id=6692205, timestamp_cols=["hyperevm_last_tx_time", "ethereum_last_tx_time"]
).cast(CLAIMERS_LAST_ACTIVE_SCHEMA)

logger.debug(
    f"Got {df.select(pl.len()).collect().item()} claimers last active records from Dune"
)

# categorizing
# if no hyperevm_last_tx_time then "never entered hyperevm"
# if hyperevm_last_tx_time < S1_END_DATE then "last seen before S1 ended"
# if hyperevm_last_tx_time >= S1_END_DATE and hyperevm_last_tx_time < S2_END_DATE then "last seen between S1 and S2"
# if hyperevm_last_tx_time >= S2_END_DATE then "last seen after S2 ended"
# if hyperevm_last_tx_time > last 30 days then "active"

categorized_df = df.with_columns(
    pl.when(pl.col("hyperevm_last_tx_time").is_null())
    .then(pl.lit("never entered hyperevm"))
    .when(pl.col("hyperevm_last_tx_time").lt(S1_END_DATE))
    .then(pl.lit("last seen before S1 ended"))
    .when(
        pl.col("hyperevm_last_tx_time")
        .ge(S1_END_DATE)
        .and_(pl.col("hyperevm_last_tx_time").lt(S2_END_DATE))
    )
    .then(pl.lit("last seen between S1 and S2"))
    .when(pl.col("hyperevm_last_tx_time").ge(S2_END_DATE))
    .then(pl.lit("last seen after S2 ended"))
    .when(
        pl.col("hyperevm_last_tx_time").gt(
            pl.col("hyperevm_last_tx_time").dt.offset_by("-30d")
        )
    )
    .then(pl.lit("active"))
    .alias("hyperevm_presence")
)

category_agg_df = (
    categorized_df.group_by("hyperevm_presence")
    .agg(
        pl.len().alias("count"),
        (pl.col("total_hwave_wei") / (10**18))
        .cast(pl.Float64)
        .sum()
        .alias("total_hwave"),
        (pl.col("total_claimed_amount") / (10**18))
        .cast(pl.Float64)
        .sum()
        .alias("total_claimed"),
        (pl.col("pending_claim_amount") / (10**18))
        .cast(pl.Float64)
        .sum()
        .alias("pending_claim"),
    )
    .with_columns(
        (pl.col("pending_claim") / pl.col("count")).alias("avg_pending"),
        (pl.col("pending_claim") / pl.col("total_hwave")).alias("pending_claim_ratio"),
    )
)

logger.debug(f"Sample records: {category_agg_df.head(3).collect()}")
category_agg_df.collect().write_csv("analysis/pending/test.csv")

total_unclaimed = categorized_df.select(
    pl.sum("pending_claim_amount")
).collect().item() / (10**18)
logger.info(f"Total unclaimed: {fmt_number(total_unclaimed)}")

# not active in hyperevm at TGE
total_unclaimed_never_in_hyperevm = categorized_df.filter(
    pl.col("hyperevm_presence").is_in(
        ["never entered hyperevm", "last seen before S1 ended"]
    )
).select(pl.sum("pending_claim_amount")).collect().item() / (10**18)
logger.info(
    f"Total unclaimed never in hyperevm: {fmt_number(total_unclaimed_never_in_hyperevm)} ({total_unclaimed_never_in_hyperevm / total_unclaimed * 100:.2f}%)"
)

# not active in hyperevm at S2 airdrop, but have claimed in S1 (thus non-zero claim)
total_unclaimed_last_seen_after_s2_ended = categorized_df.filter(
    (pl.col("hyperevm_presence").is_in(["last seen between S1 and S2"]))
    & (pl.col("total_claimed_amount").gt(0))
).select(pl.sum("pending_claim_amount")).collect().item() / (10**18)
logger.info(
    f"Total unclaimed last seen between S1 and S2 (claimed in S1): {fmt_number(total_unclaimed_last_seen_after_s2_ended)} ({total_unclaimed_last_seen_after_s2_ended / total_unclaimed * 100:.2f}%)"
)

# not active in hyperevm at S2 airdrop, and have not claimed in S1 (thus zero claim)
total_unclaimed_last_seen_after_s2_ended_no_claims = categorized_df.filter(
    (pl.col("hyperevm_presence").is_in(["last seen between S1 and S2"]))
    & (pl.col("total_claimed_amount").is_null())
).select(pl.sum("pending_claim_amount")).collect().item() / (10**18)
logger.info(
    f"Total unclaimed last seen between S1 and S2 (no claims): {fmt_number(total_unclaimed_last_seen_after_s2_ended_no_claims)} ({total_unclaimed_last_seen_after_s2_ended_no_claims / total_unclaimed * 100:.2f}%)"
)
