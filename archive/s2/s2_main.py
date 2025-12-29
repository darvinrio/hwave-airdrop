from calc.hwusd_eligible import get_hwusd_eligible
import sys
from weakref import ref
from loguru import logger
import polars as pl

from cache.proxy import get_account_endpoint_data, get_referral_map_data
from calc import destruct, hwhype_eligible
from calc.community import calculate_community_bonus
from calc.filter import filter_blacklisted_addresses
from calc.jigsaw import resolve_jigsaw_mapping
from calc.linear_distribute import linear_distribute_token
from calc.referral import calculate_referral_data
from s2_config import (
    CACHE_DIR,
    DEFI_ALLOCATION,
    ENABLE_DEBUG,
    HWHYPE_BONUS_ALLOCATION,
    HWUSD_BONUS_ALLOCATION,
    REFRESH,
    REFRESH_COMMUNITY,
    REFERRAL_ALLOCATION,
)
from utils.df_stats import log_rows, log_summarize_metrics
from utils.merkle_tree import generate_merkle_root_and_store_leaves
from utils.millify import fmt_number

logger.remove()
if ENABLE_DEBUG:
    logger.add(sys.stderr, level="DEBUG")
else:
    logger.add(sys.stderr, level="INFO")
logger.add("logs/main.log", rotation="1 MB", retention="7 days", level="INFO")
logger.info("HWAVE Airdrop")

if REFRESH:
    logger.info("Refreshing data...")
else:
    logger.warning("Using cached data...")
hwhype_df = get_account_endpoint_data(
    "hwhype_999", refresh=REFRESH, cache_dir=CACHE_DIR
)
hwhlp_df = get_account_endpoint_data("hwhlp_999", refresh=REFRESH, cache_dir=CACHE_DIR)
hwusd_df = get_account_endpoint_data("hwusd_999", refresh=REFRESH, cache_dir=CACHE_DIR)

logger.success("Data fetched successfully.")

# concatenate the two dataframes and add a base_asset column
hwhlp_df = hwhlp_df.with_columns(pl.lit("hwhlp").alias("base_asset"))
hwhype_df = hwhype_df.with_columns(pl.lit("hwhype").alias("base_asset"))
hwusd_df = hwusd_df.with_columns(pl.lit("hwusd").alias("base_asset"))
pre_filter_latest_df = pl.concat([hwhype_df, hwhlp_df, hwusd_df], how="vertical")
pre_filter_latest_df.write_csv("output/1a_pre_filter_latest.csv")
pre_jigsaw_latest_df = filter_blacklisted_addresses(pre_filter_latest_df)
pre_jigsaw_latest_df.write_csv("output/1c_pre_jigsaw_latest.csv")
latest_df = resolve_jigsaw_mapping(pre_jigsaw_latest_df)
latest_df.write_csv("output/1_latest.csv")

# log some stats like a boss
logger.info(f"Total rows in latest_df: {latest_df.height}")
logger.info(
    f"Total unique wallet addresses: {latest_df.select('wallet_address').n_unique()}"
)
unique_wallets_by_asset = latest_df.group_by("base_asset").agg(
    pl.col("wallet_address").n_unique().alias("unique_wallets")
)
logger.info(f"Unique wallets by base_asset:\n{unique_wallets_by_asset}")

# fetch referral map data
logger.info("Fetching referral map data...")
referral_df = get_referral_map_data(refresh=REFRESH, cache_dir=CACHE_DIR)
referral_df.write_csv("output/2_referral_map.csv")
logger.success("Referral map data fetched successfully.")

# log some stats about referral data
logger.info(f"Total rows in referral_df: {referral_df.height}")
logger.info(
    f"Total unique wallet addresses in referral_df: {referral_df.select('referred_address').n_unique()}"
)
logger.info(
    f"Total unique referral codes in referral_df: {referral_df.select('referral_code').n_unique()}"
)

# destruct df
logger.info("Destructing points...")
destructed_df = destruct.destruct_points(latest_df, export_pendle=True)
destructed_df.write_csv("output/3_destructed.csv")
logger.success("Destructed data calculated successfully.")

# log some stats about destructed data
logger.info(f"Total rows in destructed_df: {destructed_df.height}")
total_defi_wave = destructed_df.select("defi_wave").sum().item()
logger.info(
    f"Total DeFi WAVE points in destructed_df: {fmt_number(total_defi_wave)} [{total_defi_wave}]"
)
# calculate referral data
logger.info("Calculating referral data...")
df_with_referrals = calculate_referral_data(destructed_df, referral_df)
df_with_referrals.write_csv("output/4_df_with_referrals.csv")
logger.success("Referral data calculated successfully.")

log_rows(df_with_referrals, "df_with_referrals")
log_summarize_metrics(
    df_with_referrals,
    metrics=[
        "defi_wave",
        "referral_bonus_wave",
        "referral_code_bonus_wave",
    ],
)

logger.info(
    f"Total unique referrer addresses in df_with_referrals: {df_with_referrals.select('referrer_address').n_unique()}"
)

# calculate community bonus data
logger.info("Calculating community bonus data...")
df_with_community_bonus = calculate_community_bonus(
    df_with_referrals, refresh=REFRESH_COMMUNITY
)
df_with_community_bonus.write_csv("output/5_df_with_community_bonus.csv")
logger.success("Community bonus data calculated successfully.")

log_rows(df_with_community_bonus, "df_with_community_bonus")
log_summarize_metrics(
    df_with_community_bonus,
    metrics=[
        "defi_wave",
        "referral_bonus_wave",
        "referral_code_bonus_wave",
        "community_bonus_wave",
    ],
)

### S2 CHANGES START HERE

# sum all wave points
final_wave_df = df_with_community_bonus.with_columns(
    pl.sum_horizontal(
        [
            # 5% of total referred wave
            "referral_bonus_wave",
            # 5% boost on own points if referral code is used
            "referral_code_bonus_wave",
            # community boost applied to wave points
            "community_bonus_wave",
        ]
    ).alias("bonus_wave")
)
final_wave_df.write_csv("output/6_final_defi_wave.csv")

log_rows(df_with_community_bonus, "final_wave_df")
log_summarize_metrics(
    final_wave_df,
    metrics=[
        "defi_wave",
        "referral_bonus_wave",
        "referral_code_bonus_wave",
        "community_bonus_wave",
        "bonus_wave",
    ],
)

# hwhype eligibility calculation
hwhype_eligible_df = hwhype_eligible.get_hwhype_eligible()
hwhype_eligible_df.write_csv("output/7a_hwhype_eligible.csv")

df_with_hwhype_eligible = final_wave_df.join(
    hwhype_eligible_df.select(
        "wallet_address",
        "hwhype_bonus_eligibility",
        "eligible_hype_invariant",
    ),
    on="wallet_address",
    how="left",
).with_columns(
    pl.col("hwhype_bonus_eligibility")
    .fill_null(False)
    .cast(pl.Boolean)
    .alias("hwhype_bonus_eligibility"),
    pl.col("eligible_hype_invariant").fill_null(0.0).alias("eligible_hype_invariant"),
)
df_with_hwhype_eligible.write_csv("output/7_final_with_hwhype_eligible.csv")

# hwusd eligibility calculation
hwusd_eligible_df = get_hwusd_eligible()
hwusd_eligible_df.write_csv("output/7b_hwusd_eligible.csv")

df_with_hwusd_eligible = df_with_hwhype_eligible.join(
    hwusd_eligible_df.select(
        "wallet_address",
        "hwusd_bonus_eligibility",
        "eligible_hwusd_invariant",
    ),
    on="wallet_address",
    how="left",
).with_columns(
    pl.col("hwusd_bonus_eligibility")
    .fill_null(False)
    .cast(pl.Boolean)
    .alias("hwusd_bonus_eligibility"),
    pl.col("eligible_hwusd_invariant").fill_null(0.0).alias("eligible_hwusd_invariant"),
)
df_with_hwusd_eligible.write_csv("output/8_final_with_hwusd_eligible.csv")

# linear distribution on wave points
wave_distributed_df = linear_distribute_token(
    df_with_hwusd_eligible,
    "defi_wave",
    DEFI_ALLOCATION,
    "HWAVE",
    token_decimals=18,
    distributed_wei_column="defi_hwave_wei",
)
hwhype_bonus_distributed_df = linear_distribute_token(
    wave_distributed_df,
    "eligible_hype_invariant",
    HWHYPE_BONUS_ALLOCATION,
    "HWAVE",
    token_decimals=18,
    distributed_wei_column="hwhype_bonus_hwave_wei",
)
hwusd_bonus_distributed_df = linear_distribute_token(
    hwhype_bonus_distributed_df,
    "eligible_hwusd_invariant",
    HWUSD_BONUS_ALLOCATION,
    "HWAVE",
    token_decimals=18,
    distributed_wei_column="hwusd_bonus_hwave_wei",
)
referral_bonus_distributed_df = (
    linear_distribute_token(
        hwusd_bonus_distributed_df,
        "bonus_wave",
        REFERRAL_ALLOCATION,
        "HWAVE",
        token_decimals=18,
        distributed_wei_column="bonus_hwave_wei",
    )
    .with_columns(
        pl.sum_horizontal(
            [
                pl.col("defi_hwave_wei").cast(pl.Decimal(None, 0)),
                pl.col("hwhype_bonus_hwave_wei").cast(pl.Decimal(None, 0)),
                pl.col("hwusd_bonus_hwave_wei").cast(pl.Decimal(None, 0)),
                pl.col("bonus_hwave_wei").cast(pl.Decimal(None, 0)),
            ]
        ).alias("total_hwave_wei"),
    )
    .sort(["total_hwave_wei", "wallet_address"], descending=True)
)
referral_bonus_distributed_df.write_csv("output/9_final_distributed.csv")

referral_bonus_distributed_df = referral_bonus_distributed_df.select(
    pl.all().exclude(
        "hwhype_invariant",
        "hwhlp_invariant",
        "hwusd_invariant",
        # "referral_bonus_wave_right",
        "total_wave_decimal",
        "eligible_hype_invariant_decimal",
        # "referral_bonus_wave_decimal",
    )
).filter(pl.col("total_hwave_wei") > 0)

referral_bonus_distributed_df.write_csv("export/final_distributed_summary.csv")

# generate merkle tree and export leaves
merkle_root = generate_merkle_root_and_store_leaves(
    referral_bonus_distributed_df.rename({"total_hwave_wei": "wei_value"}).select(
        "wallet_address", "wei_value"
    ),
    output_folder_path="export",
)
logger.success(f"Merkle root generated and leaves exported. Merkle Root: {merkle_root}")

# Print non-zero count of each wei column
wei_columns = [
    col for col in referral_bonus_distributed_df.columns if col.endswith("_wei")
]
for col in wei_columns:
    non_zero_count = referral_bonus_distributed_df.filter(pl.col(col) != "0").height
    logger.info(f"Non-zero count for {col}: {non_zero_count}")
