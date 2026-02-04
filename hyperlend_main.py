from hyperlend_config import HYPERLEND_S2_SNAPSHOT_DATE_END,HYPERLEND_S2_SNAPSHOT_DATE_START
from hyperlend_config import S2_POINTS
from hyperlend_config import DECIMAL_PRECISION
from hyperlend_config import OUTPUT_DIR
from calc.destruct import destruct_points_lazy
import sys
from loguru import logger
import polars as pl
from cache.proxy import get_lazy_account_endpoint_data
from calc.filter import filter_blacklisted_addresses_lazy
from cache.proxy import get_hyperlend_points_data
from tests.hyperlend.sense_checks import (
    check_blacklist_filter_results,
    check_destructed_data,
    check_final_distribution,
    check_historical_distribution_ratios,
    check_points_conservation,
    check_points_data_integrity,
    check_ratio_calculation,
    get_ratio_bounds,
)
from hyperlend_config import (
    CACHE_DIR,
    REFRESH,
    ENABLE_DEBUG,
    HWHYPE_VAULT_ADDRESS,
)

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

# set hyperlend points for s2 into a single epoch
points_df: pl.LazyFrame = pl.DataFrame(
    {
        "start": [HYPERLEND_S2_SNAPSHOT_DATE_START],
        "end": [HYPERLEND_S2_SNAPSHOT_DATE_END],
        "totalPoints": [S2_POINTS],
    }
).lazy()
# add epoch index to points_df
points_df = points_df.with_columns(pl.col("start").rank().alias("epoch"))
points_df.collect().write_csv(f"{OUTPUT_DIR}/1_points.csv")

# Sense check: Validate points data
points_collected = points_df.collect()
check_points_data_integrity(points_collected)

# get hwhype historical data
hwhype_df = get_lazy_account_endpoint_data(
    "hwhype_999", historical=True, refresh=REFRESH, cache_dir=CACHE_DIR
).with_columns(pl.lit("hwhype").alias("base_asset"))
hwhype_df.collect().write_csv(f"{OUTPUT_DIR}/2a_pre_filter_hwhype.csv")

# filter blacklisted addresses
post_bl_hwhype_df = filter_blacklisted_addresses_lazy(hwhype_df)
post_bl_hwhype_df.collect().write_csv(f"{OUTPUT_DIR}/2_latest.csv")

# Sense check: Validate blacklist filter results
check_blacklist_filter_results(hwhype_df.collect(), post_bl_hwhype_df.collect())

# destruct df
logger.info("Destructing points...")
destructed_df = destruct_points_lazy(
    post_bl_hwhype_df,
    historical=True,
    protocol=True,
    filter_zero_points=True,
)
destructed_df.collect().write_csv(f"{OUTPUT_DIR}/3_destructed.csv")

# Sense check: Validate destructed data
destructed_collected = destructed_df.collect()
check_destructed_data(destructed_collected)

# add epoch to post_bl_hwhype_df
epoch_hwhype_df = destructed_df.join_where(
    points_df.select("start", "end", "epoch"),
    [
        pl.col("start") <= pl.col("date"),
        pl.col("end") > pl.col("date"),
    ],
    suffix="_points",
)
epoch_hwhype_df.collect().write_csv(f"{OUTPUT_DIR}/4a_epoch_hwhype.csv")

# aggregate epoch invariant points
epoch_hwhype_df_agg = epoch_hwhype_df.group_by("start", "end", "epoch").agg(
    pl.col("hwhype_invariant").sum().alias("hwhype_invariant"),
)
epoch_hwhype_df_agg.collect().write_csv(f"{OUTPUT_DIR}/4_epoch_hwhype_invariant.csv")

# calculate hyperlend point per hwhype invariant
ratio_df = (
    points_df.select("epoch", "totalPoints")
    .join(
        epoch_hwhype_df_agg.select("epoch", "hwhype_invariant"),
        on="epoch",
    )
    .sort("epoch")
    .with_columns(
        (pl.col("totalPoints") / pl.col("hwhype_invariant"))
        .cast(pl.Decimal(None, DECIMAL_PRECISION))
        .alias("ratio")
    )
)
ratio_df.collect().write_csv(f"{OUTPUT_DIR}/5_ratio.csv")

# Sense check: Validate ratio calculation
ratio_collected = ratio_df.collect()
check_ratio_calculation(ratio_collected)
min_ratio, max_ratio = get_ratio_bounds(ratio_collected)

# calculate historical distribution
dist_df = epoch_hwhype_df.join(
    ratio_df.select("epoch", "ratio"),
    on="epoch",
).with_columns(
    (pl.col("hwhype_invariant") * pl.col("ratio"))
    .cast(pl.Decimal(None, DECIMAL_PRECISION))
    .alias("points")
)
dist_df.collect().write_csv(f"{OUTPUT_DIR}/6_distribution_historical.csv")
# dist_df.filter(pl.col("wallet_address") == "0xFee2D4498085581DDE097b9924E4E3544682D767").collect().write_csv(f"{OUTPUT_DIR}/6_distribution_test.csv")

# Collect distribution data for validation
dist_collected = dist_df.collect()

# Sense check: Validate historical distribution ratios
check_historical_distribution_ratios(dist_collected, min_ratio, max_ratio)

# Sense check: Verify points conservation
total_distributed = check_points_conservation(dist_collected, points_collected)

# logger.info(f"Points DataFrame:\n{points_df.collect()}")
# logger.info(f"Epoch hwHYPE DataFrame:\n{epoch_hwhype_df.collect()}")
# logger.info(f"Ratio DataFrame:\n{ratio_df.collect()}")
# logger.info(f"Distribution DataFrame:\n{dist_df.collect()}")

# calculate distribution
final_df = dist_df.group_by("wallet_address").agg(
    pl.col("points").sum().cast(pl.Decimal(None, DECIMAL_PRECISION)).alias("points"),
    pl.col("hwhype_invariant")
    .sum()
    .cast(pl.Decimal(None, DECIMAL_PRECISION))
    .alias("hwhype_invariant"),
)
final_df.collect().write_csv(f"{OUTPUT_DIR}/7_distribution.csv")

# Sense check: Validate final distribution
final_collected = final_df.collect()
total_invariant = float(
    destructed_collected.filter(
        pl.col("date").ge(HYPERLEND_S2_SNAPSHOT_DATE_START) & pl.col("date").le(HYPERLEND_S2_SNAPSHOT_DATE_END)
    ).select(pl.col("hwhype_invariant").sum()).item()
)
check_final_distribution(
    final_collected, total_distributed, total_invariant, min_ratio, max_ratio
)

final_collected.sort(["points", "hwhype_invariant"], descending=[True, True]).write_csv(
    f"export/hyperlend_points.csv"
)

# from hyperlend_test import test
# logger.debug("TESTING...")
# test()
