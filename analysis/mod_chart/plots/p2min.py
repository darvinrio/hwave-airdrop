from ast import In
from turtle import color, title, width
import polars as pl
import altair as alt

from utils.millify import fmt_number

chart_width = 500
chart_height = 250


def plot_2min(dist_df: pl.DataFrame) -> None:

    top200_df = (
        dist_df.cast(
            {
                # "referral_rank": pl.Int32,
                "total_referred_count": pl.Float64,
                "total_referred_wave": pl.Float64,
                "bonus_eligible_defi_wave": pl.Float64,
                "yt_defi_wave": pl.Float64,
                "defi_wave": pl.Float64,
                "total_referred_yt_wave": pl.Float64,
            }
        )
        .with_columns(
            pl.col("total_referred_wave")
            .rank("dense", descending=True)
            .alias("referral_rank")
        )
        .filter(pl.col("referral_rank") <= 100)
        .with_columns(
            (pl.col("bonus_eligible_defi_wave") / pl.col("total_referred_wave"))
            .round(2)
            .alias("self_wave_per_ref_wave"),
            (pl.lit(100) - pl.col("referral_rank")).alias("rank_inv"),
            # (pl.col("yt_defi_wave") / pl.col("defi_wave")).alias(
            #     "yt_wave_per_defi_wave"
            # ),
            (pl.col("total_referred_yt_wave") / pl.col("total_referred_wave"))
            .round(2)
            .alias("yt_wave_per_defi_wave"),
        )
    )

    top200_df.select(
        "wallet_address",
        "total_referred_count",
        "self_wave_per_ref_wave",
        "yt_wave_per_defi_wave",
        # "total_referred_count",
        # "total_referred_wave",
        # "bonus_eligible_defi_wave",
        # "yt_defi_wave",
        # "defi_wave",
    ).sort(
        ["total_referred_count", "self_wave_per_ref_wave", "yt_wave_per_defi_wave"],
        descending=[False, False, True],
    ).write_csv(
        "analysis/mod_chart/top200.csv"
    )

    scheme = "purpleblue"
    base = (
        alt.Chart(top200_df)
        .mark_point(clip=True)
        .encode(
            x=alt.X(
                "total_referred_count",
                title="Referred Count",
                axis=alt.Axis(format="~s"),
                # scale=alt.Scale(type="log"),
                scale=alt.Scale(domain=[0, 5]),
            ).sort("-y"),
            y=alt.Y(
                "self_wave_per_ref_wave",
                axis=alt.Axis(format=".2%"),
                title="Eligible Wave / Referred Wave",
                # scale=alt.Scale(type="log"),
                # scale=alt.Scale(domain=[0, 0.5]),
            ),
            color=alt.Color(
                # "total_referred_wave:Q",
                "rank_inv:Q",
                title="Inverse Rank",
                scale=alt.Scale(scheme=scheme),
            ),
            tooltip=[
                "total_referred_count",
                "wallet_address",
                "referral_rank",
                alt.Tooltip("self_wave_per_ref_wave", format=".2%"),
            ],
        )
        .properties(width=chart_width, height=chart_height)
    )

    scheme = "purpleblue"
    base = (
        alt.Chart(top200_df)
        .mark_point(clip=True)
        .encode(
            x=alt.X(
                "total_referred_count",
                title="Referred Count",
                axis=alt.Axis(format="~s"),
                # scale=alt.Scale(type="log"),
                scale=alt.Scale(domain=[0, 5]),
            ).sort("-y"),
            y=alt.Y(
                "yt_wave_per_defi_wave",
                axis=alt.Axis(format=".2%"),
                title="YT Eligible Wave / Earned Wave",
                # scale=alt.Scale(type="log"),
                # scale=alt.Scale(domain=[0, 0.5]),
            ),
            color=alt.Color(
                # "total_referred_wave:Q",
                "rank_inv:Q",
                title="Inverse Rank",
                scale=alt.Scale(scheme=scheme),
            ),
            tooltip=[
                "total_referred_count",
                "wallet_address",
                "referral_rank",
                alt.Tooltip("yt_wave_per_defi_wave", format=".2%"),
            ],
        )
        .properties(width=chart_width, height=chart_height)
    )

    points_chart = (
        (base)
        .resolve_scale(y="independent", x="independent")
        .properties(
            title="Top 100 wallets",
            width=chart_width,
            height=chart_height,
        )
    )

    points_chart.save("analysis/mod_chart/viz.html")
