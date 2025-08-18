from loguru import logger
import polars as pl
import json

from cache.proxy import get_account_endpoint_data, get_referral_map_data
from calc import destruct
from calc.referral import calculate_referral_data

logger.info("henlo there")

CACHE_DIR = "cache/data"
REFRESH = False # Set to True to force refresh and fetch new data

hwhype_df = get_account_endpoint_data("hwhype_999", refresh=REFRESH, cache_dir=CACHE_DIR)
hwhlp_df = get_account_endpoint_data("hwhlp_999", refresh=REFRESH, cache_dir=CACHE_DIR)

# concatenate the two dataframes and add a base_asset column
hwhlp_df = hwhlp_df.with_columns(
    pl.lit("hwhlp").alias("base_asset")
)
hwhype_df = hwhype_df.with_columns(
    pl.lit("hwhype").alias("base_asset")
)
latest_df = pl.concat([hwhype_df, hwhlp_df], how="vertical")
latest_df.write_csv("output/1_latest.csv")

# fetch referral map data
referral_df = get_referral_map_data(refresh=REFRESH, cache_dir=CACHE_DIR)
referral_df.write_csv("output/2_referral_map.csv")

# destruct df
destructed_df = destruct.destruct_points(latest_df)
destructed_df.write_csv("output/3_destructed.csv")

# calculate referral data
df_with_referrals = calculate_referral_data(destructed_df, referral_df)
df_with_referrals.write_csv("output/4_df_with_referrals.csv")