import datetime
import altair as alt
import polars as pl

from analysis.hwhype_bal_bonus.helper.plot import plot_date_line
from s2_config  import HWHYPE_END_SNAPSHOT_DATE, HWHYPE_SNAPSHOT_DATE, THRESHOLD

chart_width = 500
chart_height = 200
hwhype_snapshot = datetime.datetime.strptime(HWHYPE_SNAPSHOT_DATE, "%Y-%m-%d %H:%M:%S")

today = datetime.date.today().isoformat()
end = datetime.datetime.strptime(
    HWHYPE_END_SNAPSHOT_DATE, "%Y-%m-%d %H:%M:%S"
).isoformat()


def plot_user(hwhype_hist_df, total_hwhype_hist_df, TEST_WALLET):

    test_df = hwhype_hist_df.filter(
        pl.col("wallet_address") == TEST_WALLET
    ).with_columns(
        (pl.col("protocol_id") + "_" + pl.col("sub_protocol_id")).alias(
            "protocol_sub_protocol"
        )
    )
    test_total_df = total_hwhype_hist_df.filter(pl.col("wallet_address") == TEST_WALLET)

    test_total_df.sort("date").write_csv(
        "analysis/hwhype_bal_bonus/csv/hwhype_bonus_test.csv"
    )
    eligibility = test_total_df.select(
        pl.col("eligible_sum").first().alias("eligible_sum")
    ).item()
    eligibility = "Eligible" if eligibility else "Not Eligible"

    # plot users balance breakdown
    balance_plot = (
        alt.Chart(test_df)
        .mark_bar(point=True)
        .encode(
            x=alt.X("date:T", title="Date"),
            y=alt.Y("latest_balance:Q", title="Latest Balance"),
            color=alt.Color("protocol_sub_protocol:N", title="Protocol ID"),
            tooltip=["date", "latest_balance", "protocol_id", "sub_protocol_id"],
        )
        .properties(
            width=chart_width,
            height=chart_height,
            title=alt.Title(
                text=f"hwHYPE Historical Balance Breakdown",
                subtitle=f"{TEST_WALLET}",
            ),
        )
    )

    # plot users scaled balance breakdown
    scaled_balance_plot = (
        alt.Chart(test_df)
        .mark_bar(point=True)
        .encode(
            x=alt.X("date:T", title="Date"),
            y=alt.Y("latest_balance_scaled:Q", title="Latest Balance Scaled"),
            color=alt.Color("protocol_sub_protocol:N", title="Protocol ID"),
            tooltip=["date", "latest_balance_scaled", "protocol_id", "sub_protocol_id"],
        )
        .properties(
            width=chart_width,
            height=chart_height,
            title=alt.Title(
                text=f"hwHYPE Historical Balance Scaled Breakdown",
                subtitle=f"{TEST_WALLET}",
            ),
        )
    )

    # plot users usd balance breakdown
    usd_balance_plot = (
        alt.Chart(test_df)
        .mark_bar(point=True)
        .encode(
            x=alt.X("date:T", title="Date"),
            y=alt.Y("latest_usd_balance:Q", title="Latest Balance Scaled"),
            color=alt.Color("protocol_sub_protocol:N", title="Protocol ID"),
            tooltip=["date", "latest_usd_balance", "protocol_id", "sub_protocol_id"],
        )
        .properties(
            width=chart_width,
            height=chart_height,
            title=alt.Title(
                text=f"hwHYPE Historical Balance USD Breakdown",
                subtitle=f"{TEST_WALLET}",
            ),
        )
    )

    # plot users total balance
    total_balance_plot = (
        alt.Chart(test_total_df)
        .mark_line(point=True)
        .encode(
            x=alt.X("date:T", title="Date"),
            y=alt.Y("total_latest_balance_scaled:Q", title="Total Latest Balance"),
            tooltip=[
                "date",
                "total_latest_balance_scaled",
                "total_latest_balance_scaled_snapshot",
            ],
        )
        .properties(
            width=chart_width,
            height=chart_height,
            title="hwHYPE Total Historical Balance",
        )
    )
    # plot users snapshot line
    snapshot_plot = (
        alt.Chart(test_total_df)
        .mark_rule(color="red", strokeDash=[4, 4])
        .encode(
            y=alt.Y(
                "total_latest_balance_scaled_snapshot:Q",  # title="Total Latest Balance Snapshot"
            ),
            tooltip=[
                "date",
                "total_latest_balance_scaled",
                "total_latest_balance_scaled_snapshot",
            ],
        )
    )
    post_snapshot = (
        total_balance_plot.mark_line(point=True, color="green")
        .encode(x2=alt.X2(datum=hwhype_snapshot))
        .transform_filter(alt.datum.Value > hwhype_snapshot)
    )
    # plot snapshot date line
    snapshot_start, snapshot_start_label = plot_date_line(
        hwhype_snapshot, label="Snapshot"
    )
    # plot snapshot end date line
    snapshot_end, snapshot_end_label = plot_date_line(end, label="End")
    # plot today date line
    # today_line, today_line_label = plot_date_line(today, label="Today")

    snapshot_chart = (
        total_balance_plot
        + snapshot_plot
        + snapshot_start
        + snapshot_start_label
        + snapshot_end
        + snapshot_end_label
        # + today_line
        # + today_line_label
        + post_snapshot
    ).properties(
        title=alt.Title(
            text=f"Snapshot vs Historical hwHYPE Total Balance",
            subtitle=f"Snapshot Date: {HWHYPE_SNAPSHOT_DATE}, Threshold: {THRESHOLD}, Eligibility: {eligibility}",
        )
    )

    combined_grid = alt.vconcat(
        alt.hconcat(balance_plot, scaled_balance_plot),
        alt.hconcat(),
        alt.hconcat(snapshot_chart, usd_balance_plot),
    ).resolve_axis(x="independent", y="independent")

    combined_grid.save("analysis/hwhype_bal_bonus/html/hwhype_balance_test.html")
