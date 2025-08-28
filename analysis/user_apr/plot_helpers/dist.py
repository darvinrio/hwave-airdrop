import altair as alt
import polars as pl
from loguru import logger


chart_width = 1000
chart_height = 300


def plot_dist(df: pl.DataFrame):

    # logger.info(f"plot_dist df: {df}")
    df.sort("apr_fdv_low", descending=True).write_csv(
        "analysis/user_apr/csv/hwave_distribution.csv"
    )

    daily_min_max = (
        alt.Chart(df)
        .mark_boxplot(
            # extent=1.5,
            # extent = "min-max",
            # median=True,
            size=10,
            median=alt.MarkConfig(color="red"),  # median line
            outliers=False,
            opacity=0.6,
        )
        .encode(
            x=alt.X("date:T", title="Date"),
            y=alt.Y(
                "apr_fdv_low:Q",
                title="Apr Estimate Low FDV",
                axis=alt.Axis(format=".1%"),
            ),
            tooltip=[
                alt.Tooltip("apr_fdv_low:Q", format=".2%"),
                "date:T",
                # alt.Tooltip('median(apr_fdv_low):Q', title='Median', format='.2f')
                # "wallet_address:N",
            ],
        )
    ).properties(
        width=chart_width,
        height=chart_height,
        title="HWave Distribution Estimate (Low FDV)",
    )

    bins = 20
    histo_df = df.filter(
        pl.col("apr_fdv_low") < 0.5
    )  # filter out extreme values for better visualization
    histo = (
        alt.Chart(histo_df)
        .mark_bar(opacity=0.6)
        .encode(
            alt.X(
                "apr_fdv_low:Q", bin=alt.Bin(maxbins=bins), title="Apr Estimate Low FDV"
            ),  # , scale=alt.Scale(type='log')),
            alt.Y("count()", title="Number of Daily entries"),
            tooltip=[
                alt.Tooltip("count()", title="Number of Users"),
                alt.Tooltip(
                    "apr_fdv_low:Q",
                    bin=alt.Bin(maxbins=bins),
                    title="Apr Estimate Low FDV ($10M FDV)",
                    format=".2%",
                ),
            ],
        )
    )
    cumu_histo = (
        alt.Chart(histo_df)
        .transform_window(
            cumulative_count="count()",
            sort=[{"field": "apr_fdv_low", "order": "ascending"}],
        )
        .mark_line(color="orange")
        .encode(
            alt.X(
                "apr_fdv_low:Q", bin=alt.Bin(maxbins=bins), title="Apr Estimate Low FDV"
            ),
            alt.Y("cumulative_count:Q", title="Cumulative"),
            tooltip=[
                alt.Tooltip("cumulative_count:Q", title="Number of Users"),
                alt.Tooltip(
                    "apr_fdv_low:Q",
                    bin=alt.Bin(maxbins=bins),
                    title="Apr Estimate Low FDV ($10M FDV)",
                    format=".2%",
                ),
                alt.Tooltip("cumulative_count:Q", title="Cumulative"),  # format=".2%"),
            ],
        )
    )
    histo_cumu = (
        (histo + cumu_histo)
        .resolve_axis(y="independent")
        .properties(
            width=chart_width,
            height=chart_height,
            title="HWave Distribution Estimate Histogram (Low FDV)($10M FDV)",
        )
    )

    combined_chart = alt.vconcat(daily_min_max, histo_cumu)

    combined_chart.save(f"analysis/user_apr/html/hwave_distribution.html")
