from decimal import Decimal
import polars as pl
from loguru import logger
import matplotlib.pyplot as plt
import numpy as np

from schema.dune import HWAVE_CLAIMS_RESULT_SCHEMA
from cache.proxy import get_dune_query_result
from utils.checksum import safe_checksum_address
from utils.millify import fmt_number

# export PYTHONPATH=$PYTHONPATH:$(pwd)

HWAVE_CLAIMS_OUTPUT_SCHEMA = pl.Schema(
    {
        "account": pl.String,
        "amount": pl.Decimal(None, 0),
        "evt_block_time": pl.Datetime("ms"),
        "evt_tx_hash": pl.String,
    }
)

claimed_df = (
    get_dune_query_result(
        query_id=6661918,
        schema_overrides=HWAVE_CLAIMS_RESULT_SCHEMA,
        timestamp_cols=["evt_block_time"],
    )
    .cast(HWAVE_CLAIMS_OUTPUT_SCHEMA)
    .with_columns(
        pl.col("account").map_elements(safe_checksum_address, return_dtype=pl.String)
    )
)
row_count = claimed_df.select(pl.len()).collect().item()
logger.info(f"Got {row_count} claimed records from Dune")
logger.info(f"sample records: {claimed_df.head(3)}")

# aggregate by account
# S2_MERKLE_UPDATE_TIMESTAMP =
agg_claims_df = claimed_df.group_by("account").agg(
    pl.col("amount").sum().alias("total_claimed_amount"),
    pl.col("evt_block_time").max().alias("last_claim_time"),
)
agg_claims_df_row_count = agg_claims_df.select(pl.len()).collect().item()
logger.info(
    f"Aggregated claimed records by account, total {agg_claims_df_row_count} accounts"
)
logger.info(f"sample aggregated records: {agg_claims_df.head(3).collect()}")

S2_AIRDROP_SCHEMA = pl.Schema(
    {
        "wallet_address": pl.String,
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
airdrop_df = (
    pl.read_csv(
        "export/combined_distributed_summary.csv", schema_overrides=S2_AIRDROP_SCHEMA
    )
    .rename({"wallet_address": "account"})
    .select("account", "total_hwave_wei")
)
logger.info(
    f"Got {len(airdrop_df)} airdrop records from export/combined_distributed_summary.csv"
)
logger.info(f"sample airdrop records: {airdrop_df.head(3)}")

pending_df = (
    airdrop_df.join(agg_claims_df.collect(), on="account", how="left")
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
assert (
    len(pending_df) == len(airdrop_df)
), "Pending claims dataframe should have the same number of accounts as airdrop dataframe"
assert pending_df.join(airdrop_df, on="account", how="inner").shape[0] == len(
    pending_df
), "Pending claims dataframe should be a subset of airdrop dataframe"
logger.info(f"Calculated pending claim amounts, total {len(pending_df)} accounts")
logger.info(f"sample pending claim records: {pending_df.head(3)}")

pending_df.filter(pl.col("pending_claim_amount").gt(0)).write_csv(
    "export/pending_claims.csv"
)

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

# price analysis
price_df = pending_df.with_columns(
    (pl.col("pending_claim_amount_hwave") * pl.lit(0.0003)).alias(
        "pending_claim_amount_usd"
    ),
).with_columns(
    pl.col("pending_claim_amount_usd")
    .log10()
    .round(1)
    .alias("pending_claim_amount_usd_log10_rounded")
)
price_agg_df = price_df.group_by("pending_claim_amount_usd_log10_rounded").agg(
    pl.col("account").count().alias("num_accounts"),
    pl.col("pending_claim_amount_hwave").sum().alias("total_pending_hwave"),
    pl.col("pending_claim_amount_usd").sum().alias("total_pending_usd"),
)
price_df.write_csv("analysis/pending/unclaimed/pending_claims_with_price.csv")
price_agg_df.write_csv("analysis/pending/unclaimed/pending_claims_price_analysis.csv")

# Plot histogram and CDF of price_agg_df
logger.info("Creating histogram and CDF plots")

# Get data sorted by log10 price
x_data = (
    price_agg_df.sort("pending_claim_amount_usd_log10_rounded")
    .select("pending_claim_amount_usd_log10_rounded")
    .to_series()
    .to_numpy()
)
y_data = (
    price_agg_df.sort("pending_claim_amount_usd_log10_rounded")
    .select("num_accounts")
    .to_series()
    .to_numpy()
)

# Calculate accounts below log10 = 0 (i.e., < $1 USD)
accounts_below_0 = y_data[x_data < 0].sum() if any(x_data < 0) else 0
total_accounts = y_data.sum()
pct_below_0 = (accounts_below_0 / total_accounts * 100) if total_accounts > 0 else 0

# Create figure with 2 subplots
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 5))

# Histogram
ax1.bar(x_data, y_data, width=0.08, alpha=0.7, edgecolor="black")
ax1.axvline(x=0, color="red", linestyle="--", linewidth=2, label="log10=0 ($1)")
ax1.set_xlabel("Pending Claim Amount USD (log10)")
ax1.set_ylabel("Number of Accounts")
ax1.set_title("Distribution of Pending Claims (Histogram)")
ax1.grid(True, alpha=0.3)
ax1.legend()
# Add text annotation
ax1.text(
    0.05,
    0.95,
    f"Accounts < $1: {int(accounts_below_0):,} ({pct_below_0:.1f}%)",
    transform=ax1.transAxes,
    fontsize=10,
    verticalalignment="top",
    bbox=dict(boxstyle="round", facecolor="wheat", alpha=0.5),
)

# CDF
cumsum = np.cumsum(y_data)
ax2.plot(x_data, cumsum, marker="o", linewidth=2, markersize=4)
ax2.axvline(x=0, color="red", linestyle="--", linewidth=2, label="log10=0 ($1)")
ax2.set_xlabel("Pending Claim Amount USD (log10)")
ax2.set_ylabel("Cumulative Number of Accounts")
ax2.set_title("Cumulative Distribution Function (CDF)")
ax2.grid(True, alpha=0.3)
ax2.legend()
# Add text annotation
cumsum_at_0 = cumsum[x_data < 0][-1] if any(x_data < 0) else 0
ax2.text(
    0.05,
    0.95,
    f"Accounts < $1: {int(accounts_below_0):,} ({pct_below_0:.1f}%)",
    transform=ax2.transAxes,
    fontsize=10,
    verticalalignment="top",
    bbox=dict(boxstyle="round", facecolor="wheat", alpha=0.5),
)

plt.tight_layout()
plt.savefig(
    "analysis/pending/unclaimed/pending_claims_distribution.png",
    dpi=300,
    bbox_inches="tight",
)
logger.info("Saved plots to analysis/pending/unclaimed/pending_claims_distribution.png")
plt.close()
