import polars as pl
import altair as alt

from utils.millify import fmt_number

chart_width = 500
chart_height = 250


def plot_40m(dist_df: pl.DataFrame) -> None:

    top200_df = (
        dist_df.cast(
            {
                "referral_rank": pl.Int32,
                "total_referred_wave": pl.Float64,
            }
        )
        .with_columns(
            pl.col("total_referred_wave")
            .rank("dense", descending=True)
            .alias("referral_rank_")
        )
        .filter(pl.col("referral_rank_") <= 75)
    )

    base = (
        alt.Chart(top200_df)
        .mark_bar()
        .encode(
            x=alt.X("referral_rank_", title="Rank").sort("-y"),
            y=alt.Y(
                "total_referred_wave",
                axis=alt.Axis(format="~s"),
                title="Total Referred Wave",
            ),
            tooltip=[
                "referral_rank_",
                "wallet_address",
                alt.Tooltip("total_referred_wave", format="~s"),
            ],
        )
    )

    mean = (
        alt.Chart(top200_df)
        .mark_rule(color="red")
        .encode(
            y=alt.Y("median(total_referred_wave):Q"),
            tooltip=[
                alt.Tooltip(
                    "median(total_referred_wave):Q",
                    format="~s",
                    title="Median Total Referred Wave",
                )
            ],
        )
    )

    label = mean.mark_text(
        y="height",
        dy=-5,
        dx=200,
        align="right",
        baseline="bottom",
        color="red",
        text=f"Median : {fmt_number(top200_df.select(pl.col('total_referred_wave').median()).item())}",
    )

    points_chart = (base + mean + label).properties(
        title="Median Referred Wave in Top 75 wallets",
        width=chart_width,
        height=chart_height,
    )

    points_chart.save("analysis/mod_chart/viz.html")
