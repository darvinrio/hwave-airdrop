import os

import polars as pl
from dotenv import load_dotenv
from loguru import logger

from analysis.sybil.data_helpers.etherscan_funding_source import (
    fetch_funding_sources_for_addresses,
)
from cache.proxy import get_account_endpoint_data

load_dotenv()
ETHERSCAN_API_KEY = os.getenv("ETHERSCAN_API_KEY")


hwhype_df = get_account_endpoint_data("hwhype_999")
hwhlp_df = get_account_endpoint_data("hwhlp_999")
hwusd_df = get_account_endpoint_data("hwusd_999")
# concatenate the two dataframes and add a base_asset column
hwhlp_df = hwhlp_df.with_columns(pl.lit("hwhlp").alias("base_asset"))
hwhype_df = hwhype_df.with_columns(pl.lit("hwhype").alias("base_asset"))
df = pl.concat([hwhype_df, hwhlp_df], how="vertical")

hyper_df = df.with_columns(
    pl.col("protocol_id").str.split("_").list.get(-1).alias("chain_id")
).filter(pl.col("chain_id") == "999")
# print
# logger.info(hyper_df.select("protocol_id").unique().sort("protocol_id").to_series().to_list())
# logger.info(f"loaded: {hyper_df.head(5)}")

hyperevm_addresses = (
    hyper_df.select("wallet_address")
    .unique()
    .sort("wallet_address")
    .to_series()
    .to_list()
)

# test_addy = ["0xFee2D4498085581DDE097b9924E4E3544682D767"]
funding_df = fetch_funding_sources_for_addresses(hyperevm_addresses, ETHERSCAN_API_KEY)
funding_df.write_csv(
    "analysis/sybil/data_helpers/csv/hyperevm_etherscan_funding_sources.csv"
)
logger.info(hyperevm_addresses)
