import datetime
import polars as pl
from loguru import logger
import altair as alt

from calc.destruct import destruct_points
from config import HWHYPE_END_SNAPSHOT_DATE, HWHYPE_SNAPSHOT_DATE, THRESHOLD

# export PYTHONPATH=$PYTHONPATH:$(pwd)

TEST_WALLET = "0xFee2D4498085581DDE097b9924E4E3544682D767"
# TEST_WALLET = "0x47eb9FCe95c1D6755Ff02e3389E2098dCa2f8FF4"
# TEST_WALLET = "0xa72a8C3aA5911b07E887deE3E86f8f58D39534dE"
# TEST_WALLET = "0x3cC961AF75174b7378f5afa4df0759De0ded6ca7"
# TEST_WALLET = "0x1D368f36b268109769910B3D305D6e9Ee9E1D016"
# TEST_WALLET = "0x3922bf5084fB9ABDA908D703760754aa9DA4B70e"
chart_width = 600
chart_height = 300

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
hwhype_hist_df = destruct_points(hwhype_hist_df, historical=True).sort("date")

snapshot_dist_df = hwhype_hist_df.filter((pl.col("date") == hwhype_snapshot)).select(
    "wallet_address", "hype_invariant"
)

hwhype_hist_df = (
    hwhype_hist_df.join(
        snapshot_dist_df,
        on="wallet_address",
        how="left",
        suffix="_snapshot",
    )
    .with_columns(
        pl.col("hype_invariant_snapshot")
        .fill_null(0.0)
        .alias("hype_invariant_snapshot")
    )
    .with_columns(
        (pl.col("hype_invariant_snapshot") * pl.lit(THRESHOLD))
        .cast(pl.Decimal(None, 6))
        .alias("hype_invariant_snapshot")
    )
)

# if date < hwhype_snapshot set 1, else set 1 if hype_invariant >= hype_invariant_snapshot
hwhype_hist_df = hwhype_hist_df.with_columns(
    pl.when(pl.col("hype_invariant_snapshot") == 0)
    .then(pl.lit(0))
    .otherwise(
        pl.when(pl.col("date") < hwhype_snapshot)
        .then(pl.lit(1))
        .otherwise(
            pl.when(pl.col("hype_invariant") >= pl.col("hype_invariant_snapshot"))
            .then(pl.lit(1))
            .otherwise(pl.lit(0))
        )
    )
    .alias("eligible")
)
# boolean sum of eligible
hwhype_hist_df = hwhype_hist_df.with_columns(
    pl.col("eligible")
    .cast(pl.Boolean)
    .all()
    .over("wallet_address")
    .alias("eligible_sum"),
    (
        pl.when(pl.col("date") <= hwhype_snapshot)
        .then(pl.col("hype_invariant"))
        .otherwise(0.0)
    )
    .sum()
    .over("wallet_address")
    .alias("hype_invariant_before_snapshot"),
)

logger.debug(hwhype_hist_df.filter(pl.col("wallet_address") == TEST_WALLET).head(30))

plot_df = hwhype_hist_df.filter(pl.col("wallet_address") == TEST_WALLET)

# convert decimal columns to float for altair
for col in plot_df.columns:
    if plot_df[col].dtype == pl.Decimal:
        plot_df = plot_df.with_columns(pl.col(col).cast(pl.Float64))

plot_df.write_csv("analysis/hwhype_bonus/hwhype_bonus_test.csv")
eligibility = plot_df.select(
    pl.col("eligible_sum").first().alias("eligible_sum")
).item()
eligibility = "Eligible" if eligibility else "Not Eligible"

# plot hype_invariant against date
hwhype_line = (
    alt.Chart(plot_df)
    .mark_line(point=True)
    .encode(
        x=alt.X("date:T"),
        y=alt.Y("hype_invariant"),
        tooltip=["date", "hype_invariant", "hype_invariant_snapshot"],
    )
)
post_snapshot = (
    hwhype_line.mark_line(point=True, color="green")
    .encode(x2=alt.X2(datum=hwhype_snapshot))
    .transform_filter(alt.datum.Value > hwhype_snapshot)
)
snapshot_start = (
    alt.Chart(pl.DataFrame({"date": [hwhype_snapshot]}))
    .mark_rule()
    .encode(x="date:T", tooltip=[alt.Tooltip("date:T", title="Snapshot Date")])
)
snapshot_start_label = snapshot_start.mark_text(
    y="height",
    dy=-10,
    dx=-10,
    align="right",
    baseline="bottom",
    text="Snapshot",
)
hwhype_snapshot_line = (
    alt.Chart(plot_df)
    .mark_line()
    .encode(
        x=alt.X("date:T"),
        y=alt.Y("hype_invariant_snapshot"),
        color=alt.value("red"),
    )
)
snapshot_chart = (
    hwhype_line
    + post_snapshot
    + snapshot_start
    + snapshot_start_label
    + hwhype_snapshot_line
).properties(
    title=alt.Title(
        text=f"Snapshot vs Historical hwHYPE",
        subtitle=f"{TEST_WALLET} - {eligibility}",
    ),
    width=chart_width,
    height=chart_height,
)

snapshot_chart.save("analysis/hwhype_bonus/hwhype_bonus_test.html")
