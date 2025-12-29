import altair as alt
import polars as pl
from loguru import logger

CHART_WIDTH = 500
CHART_HEIGHT = 250

ratio_df = pl.scan_csv("./output/hyperlend/5_ratio.csv").collect()
logger.info(ratio_df)


hyperlend_points_bar = (
    alt.Chart(ratio_df)
    .mark_bar()
    .encode(
        x="epoch",
        y="totalPoints",
    )
    .properties(width=CHART_WIDTH, height=CHART_HEIGHT)
)

ratio_line = (
    alt.Chart(ratio_df)
    .mark_line()
    .encode(x="epoch", y="ratio")
    .properties(width=CHART_WIDTH, height=CHART_HEIGHT)
)

invariant_points_bar = (
    alt.Chart(ratio_df)
    .mark_bar()
    .encode(
        x="epoch",
        y="hwhype_invariant",
    )
    .properties(width=CHART_WIDTH, height=CHART_HEIGHT)
)

chart = hyperlend_points_bar + ratio_line + invariant_points_bar
chart.save("./analysis/hyperlend_airdrop/viz/ratio.html")
