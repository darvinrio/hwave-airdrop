from typing import Literal
import requests
from calc.filter import filter_blacklisted_addresses_lazy
from s2_config import DECIMAL_PRECISION
from multicall import Call, Multicall
from typing import List, Dict, Any
from web3 import Web3
from cchecksum._checksum import to_checksum_address
from decimal import Decimal
import polars as pl
import os
from dotenv import load_dotenv
from loguru import logger

# export PYTHONPATH=$PYTHONPATH:$(pwd)
load_dotenv()
ANKR_KEY = os.getenv("ANKR_KEY")
if not ANKR_KEY:
    raise ValueError("ANKR_KEY not found in .env file")

# CONSTANTS
EULER_HWHLP_VAULT = "0x4f36Bebf5dDb4b804F9C72644aEe82BAd165BFfc"
HWHLP_ACCOUNTANT = "0x78E3Ac5Bf48dcAF1835e7F9861542c0D43D0B03E"
RATE_PRE_DIP_BLOCK = 23569864
RATE_POST_DIP_BLOCK = 23569864 + 1
NODE_URL: str = f"https://rpc.ankr.com/eth/{ANKR_KEY}"
ONE_TOKEN_WEI = 1_000_000
ONE_TOKEN_WEI_DECIMAL = Decimal("1000000.000000")
ONE_REWARD_TOKEN_WEI_DECIMAL = Decimal("1000000000000000000")
HWAVE_PRICE = Decimal("0.002")  # approx price at nov 21 00:00 utc

EULER_API = "https://indexer-main.euler.finance/v1/vault/balances?chainId=1&block={block}&vault=0x4f36Bebf5dDb4b804F9C72644aEe82BAd165BFfc&resolveSubAccounts=true"


def get_euler_balance_snapshot_from_api(block: int) -> pl.LazyFrame:
    src = EULER_API.format(block=block)
    response = requests.get(src)
    if response.status_code != 200:
        raise Exception(
            f"Failed to get euler balance snapshot from api: {response.status_code}"
        )
    data = response.json()
    balances = data.get("balances")
    if not balances:
        raise Exception(
            "Failed to get euler balance snapshot from api: balances not found"
        )
    schema = pl.Schema(
        {
            "account": pl.String,
            "balance": pl.Int128,
        }
    )
    lf = (
        pl.LazyFrame(balances, schema=schema)
        .with_columns(pl.lit(0).alias("sub_id"))
        .rename({"account": "wallet_address"})
    )
    return lf


def get_euler_balance_snapshot_from_block(web3: Web3, block: int) -> pl.LazyFrame:

    shortlist_df = pl.scan_csv(
        "sources/csv/euler_comp/euler_compensate_shortlist.csv"
    ).with_columns(
        pl.struct(["wallet_address", "sub_id"])
        .map_elements(
            lambda x: to_checksum_address(
                f"0x{int(x['wallet_address'], 16) ^ x['sub_id']:040x}"
            ),
            return_dtype=pl.Utf8,
        )
        .alias("wallet_id")
    )
    APPROX_LIST = shortlist_df.collect().to_dicts()
    vault_balance_calls: List[Call] = [
        Call(
            EULER_HWHLP_VAULT,
            ["balanceOf(address)(uint256)", a.get("wallet_id")],
            # [((a.get('wallet'), a.get('sub_id')), from_wei)]
            [(f"{a.get('wallet_address')}_{a.get('sub_id')}", lambda x: x)],
        )
        for a in APPROX_LIST
    ]

    multicall_kwargs: Dict[str, Any] = {
        "_w3": web3,
        "block_id": block,
    }
    vault_balances_result: Dict[str, Any] = Multicall(
        vault_balance_calls,
        **multicall_kwargs,
    )()
    output_list = []
    for k, v in vault_balances_result.items():
        # print(f"{k}: {v}")
        d = [
            {
                "wallet_address": k.split("_")[0],
                "sub_id": k.split("_")[1],
                "balance": v,
            }
        ]
        output_list += d
    lf = pl.LazyFrame(output_list)
    return lf


def get_euler_compensation(src: Literal["block", "api"] = "block") -> pl.LazyFrame:

    WEB_3: Web3 = Web3(Web3.HTTPProvider(NODE_URL))
    if not WEB_3.is_connected():
        raise Exception("Failed to connect to the Ethereum node")
    else:
        logger.success("Connected to the Ethereum node")

    pre_dip_constants_calls: List[Call] = [
        Call(
            HWHLP_ACCOUNTANT,
            "getRate()(uint256)",
            [("hwhlp_rate", lambda x: x)],
        ),
        Call(
            EULER_HWHLP_VAULT,
            ["previewRedeem(uint256)(uint256)", ONE_TOKEN_WEI],
            [("vault_rate", lambda x: x)],
        ),
    ]
    pre_dip_multicall_args: Dict[str, Any] = {
        "_w3": WEB_3,
        "block_id": RATE_PRE_DIP_BLOCK,
    }
    pre_dip_multicall_result = Multicall(
        pre_dip_constants_calls, **pre_dip_multicall_args
    )()
    post_dip_multicall_args: Dict[str, Any] = {
        "_w3": WEB_3,
        "block_id": RATE_POST_DIP_BLOCK,
    }
    post_dip_multicall_result = Multicall(
        pre_dip_constants_calls, **post_dip_multicall_args
    )()

    logger.debug(pre_dip_multicall_result)
    logger.debug(post_dip_multicall_result)

    decimal_columns = [
        "balance",
        "hwhlp_rate_pre_dip",
        "vault_rate_pre_dip",
        "hwhlp_rate_post_dip",
        "vault_rate_post_dip",
    ]
    if src == "api":
        balances_df = get_euler_balance_snapshot_from_api(RATE_PRE_DIP_BLOCK)
    elif src == "block":
        balances_df = get_euler_balance_snapshot_from_block(WEB_3, RATE_PRE_DIP_BLOCK)
    else:
        raise ValueError(f"Invalid source: {src}")
    df = (
        balances_df.with_columns(
            # pl.col("balance").alias("balance_raw"),
            # pl.col("balance").cast(pl.Decimal(None, DECIMAL_PRECISION+2)).alias("balance_debug"),
            pl.lit(pre_dip_multicall_result.get("hwhlp_rate")).alias(
                "hwhlp_rate_pre_dip"
            ),
            pl.lit(pre_dip_multicall_result.get("vault_rate")).alias(
                "vault_rate_pre_dip"
            ),
            pl.lit(post_dip_multicall_result.get("hwhlp_rate")).alias(
                "hwhlp_rate_post_dip"
            ),
            pl.lit(post_dip_multicall_result.get("vault_rate")).alias(
                "vault_rate_post_dip"
            ),
            pl.lit(HWAVE_PRICE).alias("hwave_price"),
        )
        .with_columns(pl.col(x).cast(pl.Decimal(None, 0)) for x in decimal_columns)
        .with_columns(
            (pl.col(x) / pl.lit(ONE_TOKEN_WEI_DECIMAL)).cast(
                pl.Decimal(None, DECIMAL_PRECISION)
            )
            for x in decimal_columns
        )
        .with_columns(
            (
                pl.col("balance")
                * pl.col("vault_rate_pre_dip")
                * pl.col("hwhlp_rate_pre_dip")
            )
            .cast(pl.Decimal(None, DECIMAL_PRECISION))
            .alias("usd_pre_dip"),
            (
                pl.col("balance")
                * pl.col("vault_rate_post_dip")
                * pl.col("hwhlp_rate_post_dip")
            )
            .cast(pl.Decimal(None, DECIMAL_PRECISION))
            .alias("usd_post_dip"),
        )
        .with_columns(
            (pl.col("usd_post_dip") - pl.col("usd_pre_dip")).alias("usd_loss")
        )
        .with_columns(
            (pl.col("usd_loss") * pl.lit(Decimal(-1)) / pl.col("hwave_price"))
            .cast(pl.Decimal(None, DECIMAL_PRECISION))
            .alias("hwave_compensation")
        )
        .with_columns(
            (pl.col("hwave_compensation") * pl.lit(ONE_REWARD_TOKEN_WEI_DECIMAL))
            .cast(pl.Decimal(28, 0))
            .alias("hwave_compensation_wei")
        )
    )
    filtered_df = filter_blacklisted_addresses_lazy(df)
    # logger.debug(df.explain(optimized=True))
    filtered_df.collect().sort("hwave_compensation", descending=True).write_csv(
        "output/91_euler_compensate.csv"
    )

    # print stats
    collect_df = filtered_df.collect()
    logger.info(
        f"Total compensation in HWAVE: {collect_df['hwave_compensation'].sum()}"
    )
    logger.info(
        f"Total compensation HWAVE wei : {collect_df['hwave_compensation_wei'].sum()}"
    )
    logger.info(f"Total compensation receivers: {collect_df.height}")
    logger.info(f"Total compensation in USD: {collect_df['usd_loss'].sum()}")

    return filtered_df
    # return df


if __name__ == "__main__":
    # df = get_euler_balance_snapshot_from_api(RATE_PRE_DIP_BLOCK)
    # logger.success(df.collect())
    df = get_euler_compensation().collect()
    # logger.success(df.sort("hwave_compensation", descending=True).select("wallet_address", "balance_raw", "balance_debug", "balance"))
    logger.success(df.sort("hwave_compensation", descending=True))
