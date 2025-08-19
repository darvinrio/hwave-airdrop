import polars as pl
from loguru import logger
import altair as alt


chart_width = 500
chart_height = 250

community_df = pl.read_csv("output/5a_community_bonus.csv")

# count of addresses per community
community_count = (
    community_df.group_by("metadata_id")
    .agg(pl.count("wallet_address").alias("count"))
    .sort("count", descending=True)
)
logger.info(f"Community count")
logger.info(community_count)
community_count.write_csv("analysis/community_multiplier/community_count.csv")

# bar plot of community counts
community_count_bar = (
    alt.Chart(community_count)
    .mark_bar()
    .encode(
        x=alt.X("metadata_id", sort="-y"),
        y=alt.Y("count"),
        tooltip=["metadata_id", "count"],
    )
    .properties(width=chart_width, height=chart_height)
)

# find total multiplier per user
total_multiplier_df = (
    (
        community_df.group_by("wallet_address")
        .agg(pl.col("multiplier").sum().round(2).alias("total_multiplier"))
        .sort("total_multiplier", descending=True)
    )
    .group_by("total_multiplier")
    .agg(pl.count("wallet_address").alias("count"))
    .sort("count", descending=True)
)

logger.info(f"Multiplier distribution")
logger.info(total_multiplier_df)
total_multiplier_df.write_csv("analysis/community_multiplier/total_multiplier_df.csv")

# bar plot of total multipliers
total_multiplier_bar = (
    alt.Chart(total_multiplier_df)
    .mark_bar()
    .encode(
        x=alt.X("total_multiplier", sort="-y"),
        y=alt.Y("count"),
        tooltip=["total_multiplier", "count"],
    )
    .properties(width=chart_width, height=chart_height)
)

combined_grid = alt.vconcat(
    alt.hconcat(community_count_bar), alt.hconcat(total_multiplier_bar)
).resolve_axis(x="independent", y="independent")

# export chart as html
combined_grid.save("analysis/community_multiplier/community_count_bar.html")
