from loguru import logger

from calc.filter import get_blacklist_data
from tests.intergrations_detect.blockscout.helpers.holders import (
    fetch_token_holders_address_info,
)
from tests.intergrations_detect.blockscout.helpers.constants import info_dict


def bulk_load():
    # bulk loading using blacklist for holder addresses
    blacklist_df = get_blacklist_data()
    ignore_list = [
        "0xB8CE59FC3717ada4C02eaDF9682A9e934F625ebb",  # USDT0 token
        "0x5d3a1Ff2b6BAb83b63cd9AD0787074081a52ef34",  # USDe token
        "0xb50A96253aBDF803D85efcDce07Ad8becBc52BD5",  # USDhl token
        "0xca79db4B49f608eF54a5CB813FbEd3a6387bC645",  # USDxl token
        "0xdAC17F958D2ee523a2206206994597C13D831ec7",  # USDT mainnet token
    ]
    info = info_dict.get("hyperevm")
    for row in blacklist_df.iter_rows(named=True):
        wallet_address = row["wallet_address"]
        if wallet_address not in ignore_list:
            logger.info(
                f"Fetching token holders for blacklisted address: {wallet_address}"
            )
            fetch_token_holders_address_info(
                wallet_address, info["url"], info["folder"]
            )
        else:
            logger.info(f"Skipping ignored blacklisted address: {wallet_address}")
