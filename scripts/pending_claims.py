from decimal import Decimal
import polars as pl
from loguru import logger

from cache.proxy import get_dune_hwave_claims
from utils.checksum import safe_checksum_address
from utils.millify import fmt_number

# export PYTHONPATH=$PYTHONPATH:$(pwd)

HWAVE_CLAIMS_RESULT_SCHEMA = pl.Schema(
    {
        "account": pl.String,
        "amount": pl.Decimal(None, 0),
        "evt_block_time": pl.Datetime("ms"),
        "evt_tx_hash": pl.String,
    }
)

claimed_df = (
    get_dune_hwave_claims()
    .cast(HWAVE_CLAIMS_RESULT_SCHEMA)
    .with_columns(
        pl.col("account").map_elements(safe_checksum_address, return_dtype=pl.String)
    )
)
logger.info(f"Got {len(claimed_df)} claimed records from Dune")
logger.info(f"sample records: {claimed_df.head(3)}")

# aggregate by account
# S2_MERKLE_UPDATE_TIMESTAMP =
agg_claims_df = claimed_df.group_by("account").agg(
    pl.col("amount").sum().alias("total_claimed_amount"),
    pl.col("evt_block_time").max().alias("last_claim_time"),
)
logger.info(
    f"Aggregated claimed records by account, total {len(agg_claims_df)} accounts"
)
logger.info(f"sample aggregated records: {agg_claims_df.head(3)}")

S2_AIRDROP_SCHEMA = pl.Schema(
    {
        "account": pl.String,
        "s1_hwave": pl.Decimal(None, 0),
        "s2_hwave": pl.Decimal(None, 0),
        "euler_compensation": pl.Decimal(None, 0),
        "s1_test": pl.Decimal(None, 0),
        "s2_test": pl.Decimal(None, 0),
        "total_hwave_wei": pl.Decimal(None, 0),
        "frontend_total_hwave_wei": pl.Decimal(None, 0),
    }
)
# combined airdrop data
airdrop_df = pl.read_csv(
    "export/combined_distributed_summary.csv", schema_overrides=S2_AIRDROP_SCHEMA
).select("account", "total_hwave_wei")
logger.info(
    f"Got {len(airdrop_df)} airdrop records from export/combined_distributed_summary.csv"
)
logger.info(f"sample airdrop records: {airdrop_df.head(3)}")

pending_df = (
    airdrop_df.join(agg_claims_df, on="account", how="left")
    .with_columns(
        (pl.col("total_hwave_wei") - pl.col("total_claimed_amount").fill_null(0)).alias(
            "pending_claim_amount"
        )
    )
    .with_columns(
        (pl.col("pending_claim_amount") / pl.lit(Decimal(1e18))).alias(
            "pending_claim_amount_hwave"
        )
    )
    .sort(pl.col("pending_claim_amount"), descending=True)
)
# check number of accounts matches airdrop_df and pending df is subset of airdrop_df
assert len(pending_df) == len(airdrop_df), (
    "Pending claims dataframe should have the same number of accounts as airdrop dataframe"
)
assert pending_df.join(airdrop_df, on="account", how="inner").shape[0] == len(
    pending_df
), "Pending claims dataframe should be a subset of airdrop dataframe"
logger.info(f"Calculated pending claim amounts, total {len(pending_df)} accounts")
logger.info(f"sample pending claim records: {pending_df.head(3)}")

pending_df.filter(pl.col("pending_claim_amount").gt(0)).write_csv("export/pending_claims.csv")

# summarize pending stats
total_pending_amount = pending_df.select(pl.col("pending_claim_amount").sum()).item()
num_pending_accounts = pending_df.filter(pl.col("pending_claim_amount") > 0).shape[0]
total_pending_amount_hwave = total_pending_amount / Decimal(1e18)
logger.info(f"Total pending claim amount (wei): {total_pending_amount}")
logger.info(
    f"Total pending claim amount (HWAVE): {fmt_number(total_pending_amount_hwave)}({total_pending_amount_hwave})"
)
logger.info(f"Number of accounts with pending claims: {num_pending_accounts}")
logger.info(
    f"Percentage of accounts with pending claims: {num_pending_accounts / len(pending_df) * 100:.2f}%"
)
logger.info(
    f"Average pending claim amount per account (HWAVE): {fmt_number(total_pending_amount_hwave / num_pending_accounts)}"
)
logger.info(f"Top 10 claims by pending amount: {pending_df.head(5)}")
