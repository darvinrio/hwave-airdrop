from typing import Dict, List
from loguru import logger
import polars as pl
import json
from pathlib import Path


def prep_label_df(address_info: List[Dict]):
    info_list = []
    for info in address_info:
        # Ensure consistent field extraction and types
        vals = {
            "wallet_address": str(info.get("hash", "")),
            "ens": info.get("ens_domain_name"),
            "is_contract": bool(info.get("is_contract", False)),
            "proxy_type": info.get("proxy_type"),
            "name": info.get("name"),
            "name_2": ", ".join(
                [
                    str(x.get("name"))
                    for x in info.get("implementations", [])
                    if x.get("name")
                ]
            ),
        }
        info_list.append(vals)
        # break
    logger.debug(f"Prepared label dataframe with {len(info_list)} entries")

    # Use explicit schema to avoid inference issues
    schema = {
        "wallet_address": pl.String,
        "ens": pl.String,
        "is_contract": pl.Boolean,
        "proxy_type": pl.String,
        "name": pl.String,
        "name_2": pl.String,
    }

    return pl.DataFrame(info_list, schema=schema)


def main():
    cache_dir = Path("cache/hyperscan_address_info")
    json_info = []
    non_cached_addresses = []

    for json_file in cache_dir.glob("*.json"):
        try:
            with open(json_file, "r") as f:
                data = json.load(f)
                json_info.append(data)
        except json.JSONDecodeError as e:
            logger.warning(
                f"Invalid cache file for {json_file}, will fetch fresh data: {e}"
            )
            non_cached_addresses.append(json_file)

    df = prep_label_df(json_info)
    return df


if __name__ == "__main__":
    df = main()
    contract_df = (
        df.filter(
            pl.col("is_contract") == True,
            # filter eip7702 proxy type
            pl.col("proxy_type") != "eip7702",
            # filter gnosis safe proxy
            pl.col("name") != "GnosisSafeProxy",
            # filter safe proxy
            pl.col("name") != "SafeProxy",
        )
        .select("wallet_address", "proxy_type", "name", "name_2")
        .sort("name")
    )
    contract_df.write_csv("analysis/sybil/data_helpers/hyperscan_contracts.csv")
    logger.info(contract_df)
