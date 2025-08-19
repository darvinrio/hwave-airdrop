from loguru import logger
import polars as pl
import json

from cache.proxy import get_account_endpoint_data, get_referral_map_data
from calc import destruct
from calc.community import calculate_community_bonus
from calc.referral import calculate_referral_data
from config import CACHE_DIR, REFRESH, REFRESH_COMMUNITY

logger.info("henlo there")


hwhype_df = get_account_endpoint_data(
    "hwhype_999", refresh=REFRESH, cache_dir=CACHE_DIR
)
hwhlp_df = get_account_endpoint_data("hwhlp_999", refresh=REFRESH, cache_dir=CACHE_DIR)

# concatenate the two dataframes and add a base_asset column
hwhlp_df = hwhlp_df.with_columns(pl.lit("hwhlp").alias("base_asset"))
hwhype_df = hwhype_df.with_columns(pl.lit("hwhype").alias("base_asset"))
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
df_with_referrals.filter(pl.col("referral_rank") <= 100).select(
    [
        "wallet_address",
        "own_referral_code",
        "total_referred_wave",
        "total_referred_count",
        "referral_rank",
    ]
).write_csv("output/4a_df_with_referrals_top_100.csv")

# calculate community bonus data
df_with_community_bonus = calculate_community_bonus(
    df_with_referrals, refresh=REFRESH_COMMUNITY
)
df_with_community_bonus.write_csv("output/5_df_with_community_bonus.csv")

# fetch hwhype historical data
hwhype_hist_df = get_account_endpoint_data(
    "hwhype_999", historical= True, refresh=REFRESH, cache_dir=CACHE_DIR
)
hwhype_hist_df.write_csv("output/1_hwhype_hist_df.csv")

final_wave_df = df_with_community_bonus.with_columns(
    pl.sum_horizontal(
        [
            # original wave points from defi positions
            "defi_wave",
            # 5% of total referred wave
            "referral_bonus_wave",
            # 5% boost on own points if referral code is used
            "referral_code_bonus_wave",
            # community boost applied to wave points
            "community_bonus_wave",
        ]
    ).alias("total_wave")
)
final_wave_df.write_csv("output/6_final_wave.csv")
