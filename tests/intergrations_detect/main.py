import polars as pl
from loguru import logger

from tests.intergrations_detect.load import load_labelled_contracts


if __name__ == "__main__":
    contract_df = load_labelled_contracts()
    contract_df = contract_df.filter(
        # filter eip7702 proxy type
        pl.col("proxy_type") != "eip7702",
        # filter gnosis safe proxy
        pl.col("name") != "GnosisSafeProxy",
        # filter safe proxy
        pl.col("name") != "SafeProxy",
        # filter zero defi wave
        pl.col("defi_wave") > 0,
        # hyperbrick liquidity book token
        (pl.col("name") != "Liquidity Book Token"),
    )

    blacklist_df = pl.read_csv("sources/csv/blacklist.csv")
    manual_filter_df = pl.read_csv(
        "tests/intergrations_detect/sources/manual_labelled.csv"
    )

    post_blacklist_df = contract_df.join(
        blacklist_df, on="wallet_address", how="left"
    ).with_columns(pl.col("reason").is_null().alias("not_blacklisted"))

    post_filter_df = post_blacklist_df.filter(pl.col("not_blacklisted") == True).drop(
        "not_blacklisted", "reason"
    )
    post_filter_df = post_filter_df.join(
        manual_filter_df, on="wallet_address", how="anti"
    )
    post_filter_df.write_csv("tests/intergrations_detect/output/pending_contracts.csv")
