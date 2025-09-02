import altair as alt
import polars as pl
from loguru import logger

chart_width = 500
chart_height = 250

def plot_top100(top100_df:pl.DataFrame):
    base = (
        alt.Chart(top100_df)
        .mark_bar()
        .encode(
            x=alt.X("referral_rank").sort("-y"),
            y=alt.Y("total_referred_wave"),
            tooltip=["referral_rank", "wallet_address", "total_referred_wave"], 
        )
    )
    
    mean = (
        alt.Chart(top100_df)
        .mark_rule(color="red")
        .encode(y="mean(total_referred_wave):Q", tooltip="mean(total_referred_wave):Q")
    )
    
    points_chart = (base + mean).properties(
        title="total_referred_wave", width=chart_width, height=chart_height
    )
    
    points_chart.save("analysis/diff_referral_attempt/viz.html")