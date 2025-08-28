import altair as alt
import polars as pl
from loguru import logger


chart_width = 500
chart_height = 200


def plot_user(df, TEST_WALLET):

    test_df = df.filter(pl.col("wallet_address") == TEST_WALLET)
    logger.info(f"test_df: {test_df}")

    # test_df = test_df.filter(pl.col("protocol_id") == "euler_col_pthwhlp_1")
    test_df.write_csv(f"analysis/user_apr/csv/user_daily_usd_balance.csv")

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
    cumu_usd_balance = (
        alt.Chart(test_df)
        .mark_line(point=True, color="orange")
        .encode(
            x="date:T",
            y="cum_usd_balance:Q",
            # color="protocol_sub_protocol:N",
            tooltip=[
                "date:T",
                "cum_usd_balance:Q",
                # "protocol_sub_protocol:N",
            ],
        )
    )

    chart = (
        (usd_balance + cumu_usd_balance)
        .resolve_scale(y="independent")
        .properties(
            title=f"User {TEST_WALLET} USD Balance Over Time",
            width=chart_width,
            height=chart_height,
        )
    )

    chart.save(f"analysis/user_apr/html/user_usd_balance_over_time.html")
