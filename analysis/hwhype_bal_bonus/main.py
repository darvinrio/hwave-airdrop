import datetime
from math import log
import polars as pl
from loguru import logger
import altair as alt

from analysis.hwhype_bal_bonus.plot import plot
from config import HWHYPE_END_SNAPSHOT_DATE, HWHYPE_SNAPSHOT_DATE, THRESHOLD

# export PYTHONPATH=$PYTHONPATH:$(pwd)

# TEST_WALLET = "0xFee2D4498085581DDE097b9924E4E3544682D767"
# TEST_WALLET = "0x47eb9FCe95c1D6755Ff02e3389E2098dCa2f8FF4"
# TEST_WALLET = "0xa72a8C3aA5911b07E887deE3E86f8f58D39534dE"
# TEST_WALLET = "0x3cC961AF75174b7378f5afa4df0759De0ded6ca7"
# TEST_WALLET = "0x1D368f36b268109769910B3D305D6e9Ee9E1D016"
# TEST_WALLET = "0x3922bf5084fB9ABDA908D703760754aa9DA4B70e"
# TEST_WALLET = "0x1002C55e7A7F36d215CB680482bCF3A078Cb6f99" # yt
# TEST_WALLET = "0x692dc86F5D1064846D2283A45DE1226b5414E587" # yt
TEST_WALLET = "0xE13689A4e7765E9FC891A5B8B672aaF229e77f91"  # yt
# TEST_WALLET = "0x075267ffcA613e8a86cb8ecA03655281A0e2137b"
# TEST_WALLET = "0x8EB0c55e0c1536182dB91f699fC85C923283FD0e"
TEST_WALLET = "0x289D8e2578d821aAad1aaaf4d26c21D8D339eFf4"

hwhype_snapshot = datetime.datetime.strptime(HWHYPE_SNAPSHOT_DATE, "%Y-%m-%d %H:%M:%S")

BALANCE_SCALING_DF = pl.DataFrame(
    [
        {"protocol_id": "hwhype_999", "scaling": 1},
        {"protocol_id": "pendlesy_hwhype_999", "scaling": 1},
        {"protocol_id": "pendlelp_hwhype_20261218_999", "scaling": 2.2},
        {"protocol_id": "pendlept_hwhype_20261218_999", "scaling": 1},
        {"protocol_id": "pendleyt_hwhype_20261218_999", "scaling": 0.1},
    ]
)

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
hwhype_hist_df = (
    hwhype_hist_df.select(
        "wallet_address",
        "date",
        "latest_balance",
        "latest_usd_balance",
        "protocol_id",
        "sub_protocol_id",
    )
    .cast(
        {
            "date": pl.Datetime,
        }
    )
    .join(BALANCE_SCALING_DF, on="protocol_id", how="left")
    .with_columns(
        (pl.col("latest_balance") * pl.col("scaling")).alias("latest_balance_scaled")
    )
)
logger.debug(f"hwhype_hist_df: {hwhype_hist_df.head(5)}")
# total by wallet_address and date
total_hwhype_hist_df = hwhype_hist_df.group_by(["wallet_address", "date"]).agg(
    pl.col("latest_balance_scaled").sum().alias("total_latest_balance_scaled")
)

# snapshot balance
snapshot_dist_df = total_hwhype_hist_df.filter(
    (pl.col("date") == hwhype_snapshot)
).select("wallet_address", "total_latest_balance_scaled")
total_hwhype_hist_df = (
    total_hwhype_hist_df.join(
        snapshot_dist_df,
        on="wallet_address",
        how="left",
        suffix="_snapshot",
    )
    .with_columns(
        pl.col("total_latest_balance_scaled_snapshot")
        .fill_null(0.0)
        .alias("total_latest_balance_scaled_snapshot")
    )
    .with_columns(
        (pl.col("total_latest_balance_scaled_snapshot") * pl.lit(THRESHOLD))
        # .cast(pl.Decimal(None, 6))
        .alias("total_latest_balance_scaled_snapshot")
    )
)


# if date < hwhype_snapshot set 1, else set 1 if total_latest_balance_scaled >= total_latest_balance_scaled_snapshot
total_hwhype_hist_df = total_hwhype_hist_df.with_columns(
    pl.when(pl.col("total_latest_balance_scaled_snapshot") == 0)
    .then(pl.lit(0))
    .otherwise(
        pl.when(pl.col("date") < hwhype_snapshot)
        .then(pl.lit(1))
        .otherwise(
            pl.when(
                pl.col("total_latest_balance_scaled")
                >= pl.col("total_latest_balance_scaled_snapshot")
            )
            .then(pl.lit(1))
            .otherwise(pl.lit(0))
        )
    )
    .alias("eligible")
)
# boolean sum of eligible
total_hwhype_hist_df = total_hwhype_hist_df.with_columns(
    pl.col("eligible")
    .cast(pl.Boolean)
    .all()
    .over("wallet_address")
    .alias("eligible_sum"),
    # (
    #     pl.when(pl.col("date") <= hwhype_snapshot)
    #     .then(pl.col("total_latest_balance_scaled"))
    #     .otherwise(0.0)
    # )
    # .sum()
    # .over("wallet_address")
    # .alias("total_latest_balance_scaled_before_snapshot"),
)


# analyze user distribution
analyze_hist_df = (
    total_hwhype_hist_df.filter(
        (pl.col("total_latest_balance_scaled_snapshot") > 0)
        & (pl.col("date") > hwhype_snapshot)
    )
    .with_columns(
        (
            pl.col("total_latest_balance_scaled")
            / pl.col("total_latest_balance_scaled_snapshot")
        ).alias("ratio")
    )
    .with_columns(pl.col("ratio").mean().over("wallet_address").alias("mean_ratio"))
)

analyze_hist_df.filter(pl.col("wallet_address") == TEST_WALLET).write_csv(
    "analysis/hwhype_bal_bonus/analyze_hist_df_test.csv"
)

plot(hwhype_hist_df, total_hwhype_hist_df, TEST_WALLET)
