import datetime
import altair as alt
import polars as pl

from config import HWHYPE_SNAPSHOT_DATE, THRESHOLD

chart_width = 500
chart_height = 200
hwhype_snapshot = datetime.datetime.strptime(HWHYPE_SNAPSHOT_DATE, "%Y-%m-%d %H:%M:%S")


def plot(hwhype_hist_df, total_hwhype_hist_df, TEST_WALLET):

    test_df = hwhype_hist_df.filter(pl.col("wallet_address") == TEST_WALLET)
    test_total_df = total_hwhype_hist_df.filter(pl.col("wallet_address") == TEST_WALLET)

    test_total_df.sort("date").write_csv("analysis/hwhype_bal_bonus/hwhype_bonus_test.csv")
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
            color=alt.Color("protocol_id:N", title="Protocol ID"),
            shape=alt.Shape("sub_protocol_id:N", title="Sub Protocol ID"),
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

    # plot users total balance
    total_balance_plot = (
        alt.Chart(test_total_df)
        .mark_line(point=True)
        .encode(
            x=alt.X("date:T", title="Date"),
            y=alt.Y("total_latest_balance:Q", title="Total Latest Balance"),
            tooltip=["date", "total_latest_balance", "total_latest_balance_snapshot"],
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
                "total_latest_balance_snapshot:Q",  # title="Total Latest Balance Snapshot"
            ),
            tooltip=["date", "total_latest_balance", "total_latest_balance_snapshot"],
        )
    )
    post_snapshot = (
        total_balance_plot.mark_line(point=True, color="green")
        .encode(x2=alt.X2(datum=hwhype_snapshot))
        .transform_filter(alt.datum.Value > hwhype_snapshot)
    )
    # plot snapshot date line
    snapshot_start = (
        alt.Chart(pl.DataFrame({"date": [hwhype_snapshot]}))
        .mark_rule(strokeDash=[2, 1])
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

    snapshot_chart = (
        total_balance_plot
        + snapshot_plot
        + snapshot_start
        + snapshot_start_label
        + post_snapshot
    ).properties(
        title=alt.Title(
            text=f"Snapshot vs Historical hwHYPE Total Balance",
            subtitle=f"Snapshot Date: {HWHYPE_SNAPSHOT_DATE}, Threshold: {THRESHOLD}, Eligibility: {eligibility}",
        )
    )

    combined_grid = alt.vconcat(
        alt.hconcat(balance_plot), alt.hconcat(snapshot_chart)
    ).resolve_axis(x="independent", y="independent")

    combined_grid.save("analysis/hwhype_bal_bonus/hwhype_balance_test.html")
