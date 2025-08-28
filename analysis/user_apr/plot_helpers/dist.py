import altair as alt
import polars as pl
from loguru import logger


chart_width = 500
chart_height = 200


def plot_dist(df):

    # dist_df = df.select(
    #     "wallet_address",
    #     "total_hwave",
    # )
    # "cum_usd_balance",
    dist_chart = (
        alt.Chart(df)
        .mark_bar()
        .encode(
            x=alt.X("cum_usd_balance:Q", title="USD cumsum"),
            y=alt.Y("apr_per_usd_balance_low:Q", title="Apr Estimate Low FDV"),
            tooltip=[
                "apr_per_usd_balance_low:Q",
                "cum_usd_balance:Q",
                "wallet_address:N",
            ],
        )
        .properties(
            title="HWave Distribution",
            width=chart_width,
            height=chart_height,
        )
    )
    df.write_csv(f"analysis/user_apr/csv/hwave_distribution.csv")

    dist_chart.save(f"analysis/user_apr/html/hwave_distribution.html")
