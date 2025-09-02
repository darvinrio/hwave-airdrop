from math import log
from loguru import logger
import polars as pl

from cache.proxy import get_hyperscan_contracts_data


def freq(df: pl.DataFrame):
    logger.info(f"loaded: {df.head(5)}")
    logger.info(f"loaded: {df.shape}")
    frequency = (
        df.group_by("contract_name").agg(pl.count()).sort("count", descending=True)
    )
    logger.info(f"frequency: {frequency.head(20)}")


df = get_hyperscan_contracts_data()

freq(df)

filter_list = [
    "HyperswapV3Pool",
    "HyperswapPair",
    "CurveStableSwap",
    "UniswapV3Pool",
    "AlgebraPool",
    "MetaMorphoV1_1",
]
filtered_df = df.filter((pl.col("contract_name").is_in(filter_list)))
filtered_df.select("contract_address").write_csv(
    "analysis/sybil/data_helpers/csv/filter.csv"
)

df = df.filter(~(pl.col("contract_name").is_in(filter_list)))
freq(df)
# df.write_csv("analysis/sybil/data_helpers/csv/blockscout_contracts.csv")

router_df = df.filter(pl.col("contract_name").str.to_lowercase().str.contains("router"))
router_df.select("contract_address").write_csv(
    "analysis/sybil/data_helpers/csv/router.csv"
)
pair_pool_df = df.filter(
    pl.col("contract_name").str.to_lowercase().str.contains("pair")
    | pl.col("contract_name").str.to_lowercase().str.contains("pool")
)
pair_pool_df.select("contract_address").write_csv(
    "analysis/sybil/data_helpers/csv/pair_pool.csv"
)

borin_df = df.filter(pl.col("contract_name") == "BoringVault")
borin_df.select("contract_address").write_csv(
    "analysis/sybil/data_helpers/csv/boring.csv"
)

ignore_list = [
    "Owner",
    "TransparentUpgradeableProxy",
    "GnosisSafeProxy",
    "ERC1967Proxy",
]
df = df.filter(
    ~(pl.col("contract_name").is_in(ignore_list)),
    ~(pl.col("contract_name").str.to_lowercase().str.contains("router")),
    ~(pl.col("contract_name").str.to_lowercase().str.contains("pair")),
    ~(pl.col("contract_name").str.to_lowercase().str.contains("pool")),
    ~(pl.col("contract_name").str.to_lowercase().str.contains("boring")),
)
freq(df)
df.write_csv("analysis/sybil/data_helpers/csv/blockscout_contracts.csv")
