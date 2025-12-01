from faster_eth_abi.utils.numeric import Decimal
from utils.millify import fmt_number
from loguru import logger
from s2_config import DECIMAL_PRECISION
import polars as pl


# logger.remove()
logger.add("logs/overflow.log", rotation="1 MB", retention="7 days", level="DEBUG")
logger.info("HWAVE Airdrop")

ONE_REWARD_TOKEN_WEI_DECIMAL = Decimal("1000000000000000000")

schema = pl.Schema(
    {
        "wallet_address": pl.String,
        "defi_wave": pl.Decimal(None, DECIMAL_PRECISION),
        "bonus_wave": pl.Decimal(None, DECIMAL_PRECISION),
        "defi_hwave_wei": pl.Decimal(None, 0),
        "bonus_hwave_wei": pl.Decimal(None, 0),
        "total_hwave_wei": pl.Decimal(None, 0),
    }
)

pre_yt_df = pl.read_csv(
    "export/final_distributed_summary_pre_yt.csv",
    infer_schema_length=0,
    schema_overrides=schema,
).select(
    "wallet_address",
    "defi_wave",
    "bonus_wave",
    "defi_hwave_wei",
    "bonus_hwave_wei",
    "total_hwave_wei",
)
post_yt_df = pl.read_csv(
    "export/final_distributed_summary.csv",
    infer_schema_length=0,
    schema_overrides=schema,
).select(
    "wallet_address",
    "defi_wave",
    "bonus_wave",
    "defi_hwave_wei",
    "bonus_hwave_wei",
    "total_hwave_wei",
)

df = pre_yt_df.join(
    post_yt_df, on="wallet_address", how="inner", suffix="_post_yt"
).with_columns(
    (pl.col("defi_hwave_wei_post_yt") - pl.col("defi_hwave_wei")).alias(
        "defi_hwave_wei_diff"
    ),
    (pl.col("bonus_hwave_wei_post_yt") - pl.col("bonus_hwave_wei")).alias(
        "bonus_hwave_wei_diff"
    ),
    (pl.col("total_hwave_wei_post_yt") - pl.col("total_hwave_wei")).alias(
        "total_hwave_wei_diff"
    ),
    (pl.col("defi_wave_post_yt") - pl.col("defi_wave")).alias("defi_wave_diff"),
    (pl.col("bonus_wave_post_yt") - pl.col("bonus_wave")).alias("bonus_wave_diff"),
)
diffs_df = df.select(
    "wallet_address",
    "defi_wave_diff",
    "bonus_wave_diff",
    "defi_hwave_wei_diff",
    "bonus_hwave_wei_diff",
    "total_hwave_wei_diff",
)
percent_diffs_df = df.select(
    "wallet_address",
    "total_hwave_wei",
    "total_hwave_wei_diff",
).with_columns(
    (pl.col("total_hwave_wei_diff") / pl.col("total_hwave_wei")).alias(
        "total_hwave_wei_diff_percent"
    )
)

# logger.debug(pre_yt_df)
# logger.debug(post_yt_df)

diffs_df.write_csv("analysis/yt_overflow/overflow.csv")
percent_diffs_df.write_csv("analysis/yt_overflow/percent_diffs.csv")

logger.debug("Total Wave Points diff")
logger.debug(
    diffs_df.select("defi_wave_diff", "bonus_wave_diff")
    .sum()
    .with_columns(
        pl.col(x)
        .map_elements(fmt_number, return_dtype=pl.String)
        .alias(f"{x}_fmt_number")
        for x in ["defi_wave_diff", "bonus_wave_diff"]
    )
)

logger.debug("Total HWAVE diff")
logger.debug(
    diffs_df.select("total_hwave_wei_diff")
    .sum()
    .with_columns(
        pl.col("total_hwave_wei_diff")
        .map_elements(fmt_number, return_dtype=pl.String)
        .alias("total_hwave_wei_diff_fmt_number")
    )
)

logger.debug("Number of increases")
logger.debug(
    diffs_df.select(pl.exclude("wallet_address"))
    .select(
        pl.all().gt(0).sum().name.suffix("_gt_0"),
    )
    .transpose(include_header=True)
)
logger.debug("Number of decreases")
logger.debug(
    diffs_df.select(pl.exclude("wallet_address"))
    .select(
        pl.all().lt(0).sum().name.suffix("_lt_0"),
    )
    .transpose(include_header=True)
)
logger.debug("Number of no change")
logger.debug(
    diffs_df.select(pl.exclude("wallet_address"))
    .select(
        pl.all().eq(0).sum().name.suffix("_eq_0"),
    )
    .transpose(include_header=True)
)

logger.debug("Top 5 increases in total_hwave_wei_diff:")
logger.debug(
    diffs_df.sort("total_hwave_wei_diff", descending=True)
    .head(10)
    .select(
        "wallet_address",
        pl.col("total_hwave_wei_diff"),
        (pl.col("total_hwave_wei_diff") / pl.lit(ONE_REWARD_TOKEN_WEI_DECIMAL))
        .map_elements(fmt_number, return_dtype=pl.String)
        .alias("total_hwave_wei_diff_fmt"),
    )
)

logger.debug("Top 5 decreases in total_hwave_wei_diff:")
logger.debug(
    diffs_df.sort("total_hwave_wei_diff", descending=False)
    .head(10)
    .select(
        "wallet_address",
        pl.col("total_hwave_wei_diff"),
        (pl.col("total_hwave_wei_diff") / pl.lit(ONE_REWARD_TOKEN_WEI_DECIMAL))
        .map_elements(fmt_number, return_dtype=pl.String)
        .alias("total_hwave_wei_diff_fmt"),
    )
)
