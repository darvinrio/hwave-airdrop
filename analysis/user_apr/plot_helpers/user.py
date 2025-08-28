import altair as alt
import polars as pl
from loguru import logger


chart_width = 500
chart_height = 300


def plot_user(df, tokens_df, TEST_WALLET):

    test_df = df.filter(pl.col("wallet_address") == TEST_WALLET)
    test_tokens_df = (
        tokens_df.filter(pl.col("wallet_address") == TEST_WALLET)
        .group_by(["date", "protocol_id"])  # , "protocol_sub_protocol"]
        .agg(
            pl.col("latest_usd_balance")
            .sum()
            .cast(pl.Float64)
            .alias("latest_usd_balance"),
            pl.col("latest_balance").sum().cast(pl.Float64).alias("latest_balance"),
            pl.col("wave").sum().cast(pl.Float64).alias("wave"),
            pl.col("tokens").sum().cast(pl.Float64).alias("tokens"),
        )
        .select(
            "date",
            "protocol_id",
            # "protocol_sub_protocol",
            "latest_usd_balance",
            "latest_balance",
            "wave",
            "tokens",
        )
    )
    logger.info(f"test_df: {test_tokens_df}")

    # test_df = test_df.filter(pl.col("protocol_id") == "euler_col_pthwhlp_1")
    test_df.write_csv(f"analysis/user_apr/csv/tokens.csv")

    breakdowns = [
        "latest_usd_balance",
        "wave",
        "tokens",
        "latest_balance",
    ]
    breakdown_charts = []
    for breakdown in breakdowns:
        breakdown_chart = (
            alt.Chart(test_tokens_df)
            .mark_area()
            .encode(
                alt.X("date:T", title="Date"),
                alt.Y(f"{breakdown}:Q", title="USD Balance"),
                # alt.Color("protocol_sub_protocol:N", title="Protocol:Sub Protocol"),
                alt.Color("protocol_id:N", title="Protocol:Sub Protocol"),
                tooltip=[
                    "date:T",
                    f"{breakdown}:Q",
                    # "protocol_sub_protocol:N",
                    "protocol_id:N",
                ],
            )
            .properties(
                title=f"{breakdown} Over Time", width=chart_width, height=chart_height
            )
        )
        breakdown_charts.append(breakdown_chart)
    usd_balance = (
        alt.Chart(test_df)
        .mark_line(point=True)
        .encode(
            x="date:T",
            y="total_usd_balance:Q",
            # color="protocol_sub_protocol:N",
            tooltip=[
                "date:T",
                "total_usd_balance:Q",
                # "protocol_sub_protocol:N",
            ],
        )
    )
    tokens = (
        alt.Chart(test_df)
        .mark_line(point=True, color="orange")
        .encode(
            x="date:T",
            y="total_tokens:Q",
            # color="protocol_sub_protocol:N",
            tooltip=[
                "date:T",
                "total_tokens:Q",
                # "protocol_sub_protocol:N",
            ],
        )
    )

    apr = (
        (
            alt.Chart(test_df)
            .mark_area(opacity=0.3)
            .encode(
                alt.X("date:T", title="Date"),
                alt.Y(
                    "apr_fdv_low:Q",
                    title="APR FDV Low (%)",
                    axis=alt.Axis(format=".1%"),
                ),
                alt.Y2("apr_fdv_high:Q", title="APR FDV High (%)"),
                tooltip=[
                    alt.Tooltip("apr_fdv_low:Q", format=".2%"),
                    alt.Tooltip("apr_fdv_high:Q", format=".2%"),
                ],
            )
        )
        .resolve_scale(y="independent")
        .properties(
            title=f"User APR (clipped at 1000%)",
            width=chart_width,
            height=chart_height,
        )
    )

    chart = (
        (usd_balance + tokens)
        .resolve_scale(y="independent")
        .properties(
            title=f"USD Balance Over Time",
            width=chart_width,
            height=chart_height,
        )
    )

    # Break breakdown_charts into rows of two
    breakdown_rows = []
    for i in range(0, len(breakdown_charts), 2):
        if i + 1 < len(breakdown_charts):
            breakdown_rows.append(
                alt.hconcat(breakdown_charts[i], breakdown_charts[i + 1])
            )
        else:
            breakdown_rows.append(breakdown_charts[i])

    grid = (
        alt.vconcat(alt.hconcat(chart, apr), *breakdown_rows)
        .configure_concat(spacing=30)
        .properties(
            title=f"User Analysis for {TEST_WALLET}",
        )
    )

    grid.save(f"analysis/user_apr/html/user_usd_balance_over_time.html")
