from calendar import c
from math import exp
import polars as pl
from loguru import logger
import altair as alt

chart_width = 500
chart_height = 250

export_df = (
    (pl.read_csv("export/final_distributed_summary.csv", infer_schema_length=0))
    .select(
        "wallet_address",
        "defi_hwave_wei",
        "hwhype_bonus_hwave_wei",
        "referral_bonus_hwave_wei",
        "total_hwave_wei",
    )
    .cast(
        {
            "defi_hwave_wei": pl.Decimal(38, 0),
            "hwhype_bonus_hwave_wei": pl.Decimal(38, 0),
            "referral_bonus_hwave_wei": pl.Decimal(38, 0),
            "total_hwave_wei": pl.Decimal(38, 0),
        }
    )
    .with_columns(
        (pl.col("defi_hwave_wei") / pl.lit(10**18))
        .cast(pl.Float64)
        .round(6)
        .alias("defi_hwave"),
        (pl.col("hwhype_bonus_hwave_wei") / pl.lit(10**18))
        .cast(pl.Float64)
        .round(6)
        .alias("hwhype_bonus_hwave"),
        (pl.col("referral_bonus_hwave_wei") / pl.lit(10**18))
        .cast(pl.Float64)
        .round(6)
        .alias("referral_bonus_hwave"),
        (pl.col("total_hwave_wei") / pl.lit(10**18))
        .cast(pl.Float64)
        .round(6)
        .alias("total_hwave"),
    )
)
# .with_columns(
#     pl.col("defi_hwave").cum_sum().over(order_by="defi_hwave", descending=True).alias("defi_hwave_cumsum"),
#     pl.col("hwhype_bonus_hwave").cum_sum().over(order_by="hwhype_bonus_hwave", descending=True).alias("hwhype_bonus_hwave_cumsum"),
#     pl.col("referral_bonus_hwave").cum_sum().over(order_by="referral_bonus_hwave", descending=True).alias("referral_bonus_hwave_cumsum"),
#     pl.col("total_hwave").cum_sum().over(order_by="total_hwave", descending=True).alias("total_hwave_cumsum"),
# )

col = "referral_bonus_hwave"
total_amt = export_df.select(pl.col(col).sum()).to_dicts()[0][col]
chart_df = (
    export_df.select("wallet_address", col)
    .filter(pl.col(col) > 0)
    .with_columns(
        pl.col(f"{col}")
        .cum_sum()
        .over(order_by=f"{col}", descending=True)
        .alias(f"{col}_cumsum"),
        (
            (pl.col(f"{col}").cum_sum().over(order_by=f"{col}", descending=True))
            / pl.lit(total_amt)
        ).alias(f"{col}_percent"),
    )
    .sort(col, descending=True)
    .with_row_index("rank")
    .filter(
        # pl.col(f"{col}_percent") <= 0.90
    )
)
chart = (
    alt.Chart(chart_df)
    .mark_bar()
    .encode(
        x=alt.X(
            "rank",
            title="Rank",
            sort="y",
        ),
        y=alt.Y(f"{col}_percent", title=col, axis=alt.Axis(format="%")),
        tooltip=[
            "rank",
            "wallet_address",
            col,
            alt.Tooltip(f"{col}_percent", format=".2%"),
        ],
    )
    .properties(width=chart_width, height=chart_height)
)

chart_df.write_csv(f"analysis/final_airdrop/{col}_distribution.csv")
chart.save(f"analysis/final_airdrop/{col}.html")
logger.info(f"{chart_df.head(5)}")

# Log distribution checkpoints
logger.info(f"Total amount distributed: {total_amt:,.6f} {col}")
logger.info(f"Total number of wallets: {len(chart_df):,}")

checkpoints = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1]
distribution_data = []
for checkpoint in checkpoints:
    wallets_at_checkpoint = chart_df.filter(
        pl.col(f"{col}_percent") <= checkpoint
    ).height
    if wallets_at_checkpoint > 0:
        percentage = checkpoint * 100
        distribution_data.append(
            {"wallets": wallets_at_checkpoint, "percentage": f"{percentage:.0f}%"}
        )

distribution_df = pl.DataFrame(distribution_data)
logger.info(distribution_df)
