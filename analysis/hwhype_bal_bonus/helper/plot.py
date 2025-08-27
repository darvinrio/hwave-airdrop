import altair as alt
import polars as pl
import datetime


def plot_date_line(date: str, label: str = "Snapshot"):
    snapshot_start = (
        alt.Chart(pl.DataFrame({"date": [date]}))
        .mark_rule(strokeDash=[2, 1])
        .encode(x="date:T", tooltip=[alt.Tooltip("date:T", title=f"{label} Date")])
    )
    snapshot_start_label = snapshot_start.mark_text(
        y="height",
        dy=-10,
        dx=-10,
        align="right",
        baseline="bottom",
        text=f"{label}",
    )
    
    return snapshot_start, snapshot_start_label