import datetime
from loguru import logger
import polars as pl

from s2_config  import HWHYPE_END_SNAPSHOT_DATE, HWHYPE_SNAPSHOT_DATE


hwhype_snapshot = datetime.datetime.strptime(HWHYPE_SNAPSHOT_DATE, "%Y-%m-%d %H:%M:%S")

# TODAY = datetime.date.today().isoformat()
TODAY = datetime.datetime.strptime(
    HWHYPE_END_SNAPSHOT_DATE, "%Y-%m-%d %H:%M:%S"
).isoformat()

hwhype_hist_df = (
    pl.read_csv("cache/data/1_hwhype_999__endpoint_account_historical_staging.csv")
    .with_columns(pl.lit("hwhype").alias("base_asset"))
    .filter(pl.col("date") <= TODAY)
)
# breakdown by protocol_id and sub_protocol_id
hwhype_hist_df = hwhype_hist_df.select(
    "wallet_address", "date", "latest_balance", "protocol_id", "sub_protocol_id"
).cast(
    {
        "date": pl.Datetime,
    }
)

logger.debug(
    f"unique protocol: {hwhype_hist_df.unique('protocol_id').sort('protocol_id').select('protocol_id')}"
)

# find addresses with balance at snapshot and yt balance after snapshot
snapshot_dist_df = (
    hwhype_hist_df.filter(
        (pl.col("date") == hwhype_snapshot) & (pl.col("latest_balance") > 0)
    )
    .select("wallet_address")
    .unique(pl.col("wallet_address"))
)
yt_df = (
    hwhype_hist_df.filter(
        (pl.col("protocol_id") == "pendleyt_hwhype_20261218_999")
        & (pl.col("latest_balance") > 0)
    )
    .select("wallet_address")
    .unique(pl.col("wallet_address"))
)
lp_df = (
    hwhype_hist_df.filter(
        (pl.col("protocol_id") == "pendlelp_hwhype_20261218_999")
        & (pl.col("latest_balance") > 0)
    )
    .select("wallet_address")
    .unique(pl.col("wallet_address"))
)

# find_df = snapshot_dist_df.join(yt_df, on="wallet_address", how="inner")
find_df = snapshot_dist_df.join(lp_df, on="wallet_address", how="inner")

find_df.sort("wallet_address").write_csv("analysis/hwhype_bal_bonus/csv/find.csv")
