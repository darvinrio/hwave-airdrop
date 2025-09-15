import polars as pl
import altair as alt

from utils.millify import fmt_number

chart_width = 500
chart_height = 250


def plot_20count(dist_df: pl.DataFrame) -> None:

    top200_df = dist_df.cast(
        {
            "referral_rank": pl.Int32,
            "total_referred_count": pl.Float64,
        }
    ).filter(pl.col("referral_rank") <= 100)

    base = (
        alt.Chart(top200_df)
        .mark_bar()
        .encode(
            x=alt.X("referral_rank", title="Rank").sort("-y"),
            y=alt.Y(
                "total_referred_count",
                axis=alt.Axis(format="~s"),
                title="Total Referred Wallets",
            ),
            tooltip=[
                "referral_rank",
                "wallet_address",
                alt.Tooltip("total_referred_count", format="~s"),
            ],
        )
    )

    mean = (
        alt.Chart(top200_df)
        .mark_rule(color="red")
        .encode(
            y=alt.Y("mean(total_referred_count):Q"),
            tooltip=[
                alt.Tooltip(
                    "mean(total_referred_count):Q",
                    format="~s",
                    title="Mean Referred Wallets",
                )
            ],
        )
    )

    label = mean.mark_text(
        y="height",
        dy=-10,
        dx=155,
        align="right",
        baseline="bottom",
        color="red",
        text=f"mean : {fmt_number(top200_df.select(pl.col('total_referred_count').mean()).item())}",
    )

    points_chart = (base + mean + label).properties(
        title="Mean Referred Wallets in Top 100 wallets",
        width=chart_width,
        height=chart_height,
    )

    points_chart.save("analysis/mod_chart/viz.html")
