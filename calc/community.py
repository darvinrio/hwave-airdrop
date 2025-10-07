import polars as pl
from loguru import logger

from cache.proxy import get_referral_map_data
from config import (
    DECIMAL_PRECISION,
    REFERRAL_COMMUNITY_NO_REFERRAL_BOOST,
    COMMUNITY_SNAPSHOT_TIMESTAMP,
)
from sources.api.fetch_endpoint import fetch_and_parse_to_df
from sources.api.hyperscan_holders_endpoint import fetch_hyperscan_paginated_to_df
from utils.checksum import safe_checksum_address
from datetime import datetime


def refresh_community_data() -> pl.DataFrame:
    liquidityland_endpoint = (
        "https://api.liquidity.land/project/cmc8vw8gx0002rg0iagv528eh/activities.json"
    )
    liquidityland_jmespath_query = "[]"  # Extract all elements in the list
    liquidityland_df = fetch_and_parse_to_df(
        liquidityland_endpoint, liquidityland_jmespath_query
    )
    if liquidityland_df.is_empty():
        logger.warning("liquidity land api return empty df, not updating data")
    else:
        liquidityland_df.write_csv("sources/csv/multiplier_sources/liquidityland.csv")

    otties_endpoint = "https://server.oddotties.com/snapshot?contractAddress=0x43A9652E2B3cE8970e8d33d8C34252a59a6596Aa&excludeListed=false&toCSV=false"
    otties_jmespath_query = "data"
    otties_df = fetch_and_parse_to_df(otties_endpoint, otties_jmespath_query)
    if otties_df.is_empty():
        logger.warning("otties api return empty df, not updating data")
    else:
        otties_df.write_csv("sources/csv/multiplier_sources/otties.csv")

    pips_nft_address = "0xbc4a26ba78ce05E8bCbF069Bbb87FB3E1dAC8DF8"
    pips_df = fetch_hyperscan_paginated_to_df(pips_nft_address)
    if pips_df.is_empty():
        logger.warning("pips api return empty df, not updating data")
    else:
        pips_df.write_csv("sources/csv/multiplier_sources/pips.csv")

    hlnames_nft_address = "0x1d9d87eBc14e71490bB87f1C39F65BDB979f3cb7"
    hlnames_df = fetch_hyperscan_paginated_to_df(hlnames_nft_address)
    if hlnames_df.is_empty():
        logger.warning("hlnames api return empty df, not updating data")
    else:
        hlnames_df.write_csv("sources/csv/multiplier_sources/hlnames.csv")


def get_referral_community_data() -> pl.DataFrame:
    referral_map_df = get_referral_map_data()
    referral_boost_df = pl.read_csv("sources/csv/referral_boost.csv")

    referral_community_df = (
        referral_map_df.join(
            referral_boost_df, left_on="referral_code", right_on="referral_id"
        )
        .select(
            [
                "referred_address",
                "metadata_id",
                "multiplier",
            ]
        )
        .rename({"referred_address": "wallet_address"})
    )

    if REFERRAL_COMMUNITY_NO_REFERRAL_BOOST:
        referral_community_df = referral_community_df.with_columns(
            (pl.col("multiplier") - 0.05).alias("multiplier")
        )

    # logger.info("Loaded referral community data")
    # logger.info(referral_community_df.head())

    return referral_community_df


def load_community_data() -> pl.DataFrame:
    savethewhales_df = pl.read_csv("sources/csv/multiplier_sources/savethewhales.csv")
    liquians_df = pl.read_csv("sources/csv/multiplier_sources/liquians.csv")
    catbal_df = pl.read_csv("sources/csv/multiplier_sources/catbal.csv")
    baldbros_df = pl.read_csv("sources/csv/multiplier_sources/baldbros.csv")
    defiwhale_extra_df = pl.read_csv(
        "sources/csv/multiplier_sources/defiwhale_extra.csv"
    )
    mrblock_df = pl.read_csv("sources/csv/multiplier_sources/mrblock.csv")
    # referrals without a referrer source
    no_addy_df = pl.read_csv("sources/csv/multiplier_sources/no_addy.csv")
    # api sources
    pips_df = pl.read_csv("sources/csv/multiplier_sources/pips.csv")
    hlnames_df = pl.read_csv("sources/csv/multiplier_sources/hlnames.csv")
    liquidityland_df = pl.read_csv("sources/csv/multiplier_sources/liquidityland.csv")
    otties_df = pl.read_csv("sources/csv/multiplier_sources/otties.csv")
    purrtardio_df = pl.read_csv("sources/csv/multiplier_sources/purrtardio.csv")

    multiplier_sources = [
        (savethewhales_df, "savethewhales", 0.05),
        (liquians_df, "liquina", 0.05),
        (catbal_df, "catbal", 0.05),
        (baldbros_df, "baldbros", 0.05),
        (defiwhale_extra_df, "defiwhale", 0.10),
        (mrblock_df, "mrblock", 0.05),
        # 5% since, their referral activation will be handled separately
        (no_addy_df, "no_addy", 0.05),
        # 5% since they will only get referral activation
        # api sources
        (pips_df, "pip", 0.05),
        (hlnames_df, "hl_names", 0.05),
        (liquidityland_df, "liquidity_land", 0.05),
        (otties_df, "odd_otties", 0.05),
        (purrtardio_df, "purrtardio", 0.05),
    ]

    multiplier_dfs = []
    for df, metadata_id, multiplier in multiplier_sources:
        if not df.is_empty():
            temp_df = df[["wallet_address"]]
            # Apply web3 checksum to wallet addresses
            temp_df = temp_df.with_columns(
                pl.col("wallet_address").map_elements(
                    safe_checksum_address, return_dtype=pl.String
                )
            )
            # Drop duplicates, nulls, sort
            temp_df = (
                temp_df.unique()
                .filter(pl.col("wallet_address").is_not_null())
                .sort("wallet_address")
            )
            temp_df = temp_df.with_columns(
                [
                    pl.lit(metadata_id).alias("metadata_id"),
                    pl.lit(multiplier).alias("multiplier"),
                ]
            )
            multiplier_dfs.append(temp_df)

    referral_community_df = get_referral_community_data()
    multiplier_dfs.append(referral_community_df)

    return (
        pl.concat(multiplier_dfs)
        if multiplier_dfs
        else pl.DataFrame(columns=["wallet_address", "metadata_id", "multiplier"])
    )


def calculate_community_bonus(
    df_with_referrals: pl.DataFrame, refresh=False
) -> pl.DataFrame:
    if refresh:
        now = datetime.now()
        snapshot_time = datetime.strptime(
            COMMUNITY_SNAPSHOT_TIMESTAMP, "%Y-%m-%d %H:%M:%S"
        )
        if now >= snapshot_time:
            logger.info(
                "Current time is after or equal to COMMUNITY_SNAPSHOT_TIMESTAMP, not refreshing community data."
            )
        else:
            logger.info("Refreshing community data...")
            refresh_community_data()

    community_bonus_df = load_community_data()
    community_bonus_df.write_csv("output/5a_community_bonus.csv")

    community_bonus_agg_df = (
        community_bonus_df.group_by("wallet_address")
        .agg(
            pl.col("multiplier").sum().round(2).alias("community_multiplier"),
            pl.col("metadata_id").unique().alias("metadata_ids"),
        )
        .with_columns(
            pl.col("metadata_ids").list.sort().list.join(",").alias("metadata_ids")
        )
    )
    community_bonus_agg_df.write_csv("output/5b_community_bonus_agg.csv")

    # join with the input DataFrame
    df = (
        df_with_referrals.join(community_bonus_agg_df, on="wallet_address", how="left")
        .with_columns(
            pl.col("community_multiplier")
            .fill_null(0.0)
            .cast(pl.Decimal(None, DECIMAL_PRECISION))
            .alias("community_multiplier"),
        )
        .with_columns(
            (pl.col("community_multiplier") * pl.col("bonus_eligible_defi_wave"))
            .cast(pl.Decimal(None, DECIMAL_PRECISION))
            .alias("community_bonus_wave")
        )
    )

    return df
