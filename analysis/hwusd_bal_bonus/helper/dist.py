import datetime
from loguru import logger
import polars as pl
import altair as alt

from s2_config import HWUSD_SNAPSHOT_DATE

hwusd_snapshot = datetime.datetime.strptime(HWUSD_SNAPSHOT_DATE, "%Y-%m-%d %H:%M:%S")


def plot_dist(total_hwusd_hist_df: pl.DataFrame):
    # analyze user distribution
    analyze_hist_df = (
        total_hwusd_hist_df.filter(
            (pl.col("total_latest_balance_scaled_snapshot") > 0)
            & (pl.col("date") > hwusd_snapshot)
        )
        .with_columns(
            (
                pl.col("total_latest_balance_scaled")
                / pl.col("total_latest_balance_scaled_snapshot")
            ).alias("ratio")
        )
        .with_columns(
            pl.col("ratio")
            .clip(upper_bound=1)
            .mean()
            .over("wallet_address")
            .alias("mean_ratio"),
            pl.col("total_latest_balance_scaled")
            .mean()
            .over("wallet_address")
            .alias("mean_total_latest_balance_scaled"),
            pl.col("date").max().over("wallet_address").alias("max_date"),
        )
        .with_columns(pl.col("mean_ratio").clip(upper_bound=1).alias("mean_ratio"))
        .select(
            "wallet_address",
            "eligible_sum",
            "mean_ratio",
            "max_date",
            "mean_total_latest_balance_scaled",
            "total_latest_balance_scaled_snapshot",
        )
        .unique()
    )

    analyze_hist_df = analyze_hist_df.filter(pl.col("mean_ratio") < 1)
    logger.info(f"analyze_hist_df: {analyze_hist_df.shape}")

    # .filter(pl.col("wallet_address") == TEST_WALLET)
    analyze_hist_df.sort("wallet_address").write_csv(
        "analysis/hwusd_bal_bonus/csv/analyze_hist_df_test.csv"
    )

    bins = 10
    scheme = "purpleblue"
    hist_plot = (
        alt.Chart(analyze_hist_df)
        .mark_bar()
        .encode(
            alt.X("mean_ratio:Q", bin=alt.Bin(maxbins=bins)),
            alt.Y("count()"),
            #   , scale=alt.Scale(type='log')),
            color=alt.Color(
                "mean_ratio:Q",
                bin=alt.Bin(maxbins=bins),
                scale=alt.Scale(scheme=scheme),
            ),
            tooltip=[
                "count()",
                alt.Tooltip(
                    "mean_ratio:Q", bin=alt.Bin(maxbins=bins), title="Mean Ratio"
                ),
            ],
        )
    )
    scatter_plot = (
        alt.Chart(analyze_hist_df)
        .mark_point()
        .encode(
            alt.X(
                "total_latest_balance_scaled_snapshot:Q", scale=alt.Scale(type="log")
            ),
            alt.Y("mean_total_latest_balance_scaled:Q", scale=alt.Scale(type="log")),
            tooltip=[
                "total_latest_balance_scaled_snapshot",
                "mean_total_latest_balance_scaled",
                "mean_ratio",
                "wallet_address",
            ],
            color=alt.Color(
                "mean_ratio:Q",
                bin=alt.Bin(maxbins=bins),
                scale=alt.Scale(scheme=scheme),
            ),
        )
    )

    date_agg_df = analyze_hist_df.group_by("max_date").agg(
        pl.col("wallet_address").count().alias("count")
    )
    bar_plot = (
        alt.Chart(date_agg_df)
        .mark_bar()
        .encode(
            alt.X("max_date:T"),
            alt.Y("count:Q"),
            tooltip=["count", "max_date"],
        )
    )
    combined_grid = alt.vconcat(hist_plot, scatter_plot, bar_plot).resolve_axis(
        x="independent", y="independent"
    )

    combined_grid.save("analysis/hwusd_bal_bonus/html/hist_plot.html")
