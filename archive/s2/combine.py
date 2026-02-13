from decimal import Decimal

import polars as pl
from loguru import logger

from calc.euler_compensate import get_euler_compensation
from utils.merkle_tree import generate_merkle_root_and_store_leaves

ONE_REWARD_TOKEN_WEI_DECIMAL = Decimal("1000000000000000000")
schema = pl.Schema(
    {
        "wallet_address": pl.String(),
        "total_hwave_wei": pl.Decimal(28, 0),
    }
)

s1_df = (
    pl.scan_csv(
        "export/final_distributed_summary_s1.csv",
        schema_overrides=schema,
        infer_schema_length=0,
    )
    .select("wallet_address", "total_hwave_wei")
    .with_columns(pl.lit("s1_hwave").alias("source"))
)
s2_df = (
    pl.scan_csv(
        "export/final_distributed_summary.csv",
        schema_overrides=schema,
        infer_schema_length=0,
    )
    .select("wallet_address", "total_hwave_wei")
    .with_columns(pl.lit("s2_hwave").alias("source"))
)
euler_compensation_df = (
    get_euler_compensation()
    .select("wallet_address", "hwave_compensation_wei")
    # .cast({
    # "hwave_compensation_wei": pl.Decimal(28, 0),
    # })
    .rename({"hwave_compensation_wei": "total_hwave_wei"})
    .with_columns(pl.lit("euler_compensation").alias("source"))
)
euler_compensation_df.collect().sort("total_hwave_wei", descending=True).write_csv(
    "output_combined/euler_compensation_summary.csv"
)
# empty euler compensation df
# euler_compensation_df = pl.LazyFrame(
#     schema={
#         "wallet_address": pl.String,
#         "total_hwave_wei": pl.Decimal(28, 0),
#         "source": pl.String,
#     }
# )
test_wallet_df = pl.scan_csv(
    "sources/csv/test_drop_wallets.csv",
    schema_overrides=schema,
    infer_schema_length=0,
)

# pivot method
# c_df = pl.concat([s1_df, s2_df]).collect().pivot(
#     on="source",
#     index="wallet_address",
#     values="total_hwave_wei",
# )

unique_cols = ["s1_hwave", "s2_hwave", "euler_compensation", "s1_test", "s2_test"]
non_euler_cols = ["s1_hwave", "s2_hwave", "s1_test", "s2_test"]
c_df = (
    pl.concat([s1_df, s2_df, euler_compensation_df, test_wallet_df])
    .group_by("wallet_address")
    .agg(
        pl.col("total_hwave_wei").filter(pl.col("source") == col).sum().alias(col)
        for col in unique_cols
    )
    .with_columns(
        pl.sum_horizontal(unique_cols).alias("total_hwave_wei"),
        pl.sum_horizontal("s2_hwave", "s2_test", "euler_compensation").alias(
            "frontend_total_hwave_wei"
        ),
    )
)
c_df.collect().sort("total_hwave_wei", descending=True).write_csv(
    "export/combined_distributed_summary.csv"
)

logger.debug(c_df.collect())
logger.debug("test")
test_wallet = "0x022E3cE4EdA264B3e3FEf62036c8182cEb88e6Ce"
test_wallet_s1 = 1861952506265725170272450
test_wallet_s2 = 139252824161607946625541
test_wallet_total_alloc = test_wallet_s1 + test_wallet_s2
logger.debug(c_df.filter(pl.col("wallet_address") == test_wallet).collect())

s1_root = "0xa609e5161f4a7a0f616710593d0010106aacd1971eb81acd5a194691899d664d"
# s2_root = "0x3bf43f27fe25c9b61cdf7c2d16fe9f8331b3ff2419991ac95a4511684cdd685c"
# post cheezel
# s2_root = "0x2cce380a104b0c31e254509c9f82d4b9f52e38726390f9974a7fb6bb20ced69b"
non_euler_root = "0x8394448b7e7ee1a5ace4c34f8bbe29bb70419d2f31df4bc64eedb5d402573eb3"
# post yt bug + hwusd bonus
s2_root = "0x55cd1fc99f5bf45eae2e9894d2e80fa1e132a2a3e18e8eb52bde6aa6ac12e2df"

s1_new_df = (
    c_df.filter(pl.col("s1_hwave") > 0)
    .rename({"s1_hwave": "wei_value"})
    .select("wallet_address", "wei_value")
    .collect()
)
s1_merkle_root = generate_merkle_root_and_store_leaves(
    s1_new_df,
    output_folder_path="combined_export/s1",
)
s2_new_df = (
    c_df.filter(pl.col("s2_hwave") > 0)
    .rename({"s2_hwave": "wei_value"})
    .select("wallet_address", "wei_value")
    .collect()
)
s2_merkle_root = generate_merkle_root_and_store_leaves(
    s2_new_df,
    output_folder_path="combined_export/s2",
)
non_euler_df = (
    c_df.with_columns(
        pl.sum_horizontal(non_euler_cols).alias("non_euler_total_hwave_wei")
    )
    .filter(pl.col("non_euler_total_hwave_wei") > 0)
    .rename({"non_euler_total_hwave_wei": "wei_value"})
    .select("wallet_address", "wei_value")
    .collect()
)
non_euler_merkle_root = generate_merkle_root_and_store_leaves(
    non_euler_df,
    output_folder_path="combined_export/non_euler",
)

if s1_root != s1_merkle_root:
    logger.error(f"S1 root mismatch: {s1_root} != {s1_merkle_root}")
else:
    logger.success(f"S1 root match: {s1_root} == {s1_merkle_root}")
if s2_root != s2_merkle_root:
    logger.error(f"S2 root mismatch: {s2_root} != {s2_merkle_root}")
else:
    logger.success(f"S2 root match: {s2_root} == {s2_merkle_root}")
if non_euler_root != non_euler_merkle_root:
    logger.error(
        f"Non Euler root mismatch: {non_euler_root} != {non_euler_merkle_root}"
    )
else:
    logger.success(f"Non Euler root match: {non_euler_root} == {non_euler_merkle_root}")

merkle_root = generate_merkle_root_and_store_leaves(
    c_df.rename({"total_hwave_wei": "wei_value"})
    .filter(pl.col("wei_value") > 0)
    .select("wallet_address", "wei_value")
    .collect(),
    output_folder_path="combined_export/final",
)
logger.success(f"Merkle root generated and leaves exported. Merkle Root: {merkle_root}")

a_df = (
    c_df.select(
        [pl.col(x).sum().alias(f"{x}_wei") for x in unique_cols]
        + [pl.col("total_hwave_wei").sum().alias("total_hwave_wei")]
    )
    .collect()
    .transpose(include_header=True, header_name="allocs")
    .with_columns(
        pl.col("column_0").alias("wei"),
        (pl.col("column_0") / pl.lit(ONE_REWARD_TOKEN_WEI_DECIMAL)).alias("adj"),
    )
    .drop("column_0")
)
logger.debug(a_df)
