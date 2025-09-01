import polars as pl
import altair as alt
from loguru import logger
import json

airdrop_amount = 0.01 * 1e9
chart_width = 500
chart_height = 250

latest_df = pl.read_csv("output/3_destructed.csv")
referral_df = pl.read_csv("output/2_referral_map.csv")

concat_df = latest_df.join(
    referral_df, how="left", left_on="wallet_address", right_on="referred_address"
).select(pl.all().exclude("points"))

# find total points per referred_address
total_referred_points_df = (
    concat_df.group_by(["referrer_address", "referral_code"])
    .agg(
        pl.col("defi_wave").sum().alias("total_referred_wave"),
        pl.col("yt_defi_wave").sum().alias("total_referred_yt_wave"),
        pl.col("wallet_address").count().alias("total_referred_count"),
        pl.col("defi_wave").mean().alias("mean_referred_wave"),
        pl.col("defi_wave").median().alias("median_referred_wave"),
        pl.col("defi_wave").quantile(0.8).alias("quantile_referred_wave"),
    )
    .with_columns(
        pl.col("total_referred_wave")
        .rank("dense", descending=True)
        .alias("referral_rank"),
    )
)
top100_df = (
    total_referred_points_df.filter(
        pl.col("referral_rank") <= 100, pl.col("referrer_address").is_not_null()
    )
    .select(
        [
            "referrer_address",
            "referral_code",
            "total_referred_wave",
            "total_referred_yt_wave",
            "total_referred_count",
            "referral_rank",
            # "mean_referred_wave",
            # "median_referred_wave",
            # "quantile_referred_wave",
        ]
    )
    .with_columns(
        (pl.col("total_referred_yt_wave") / pl.col("total_referred_wave")).alias(
            "yt_ratio"
        )
    )
    .rename({"referrer_address": "wallet_address"})
)

# logger.info(top100_df.head(5))

points_bar = (
    alt.Chart(top100_df)
    .mark_bar()
    .encode(
        #   x=alt.X('wallet_address').sort('-y'),
        x=alt.X("referral_rank").sort("-y"),
        y=alt.Y("total_referred_wave"),
        tooltip=["referral_rank", "wallet_address", "total_referred_wave"],
    )
)
points_mean = (
    alt.Chart(top100_df)
    .mark_rule(color="red")
    .encode(y="mean(total_referred_wave):Q", tooltip="mean(total_referred_wave):Q")
)
points_chart = (points_bar + points_mean).properties(
    title="total_referred_wave", width=chart_width, height=chart_height
)

# yt points bar
yt_points_bar = (
    alt.Chart(top100_df)
    .mark_bar()
    .encode(
        x=alt.X("referral_rank").sort("-y"),
        y=alt.Y("total_referred_yt_wave", title="total_referred_yt_wave"),
        tooltip=[
            "referral_rank",
            "wallet_address",
            "total_referred_yt_wave",
            "yt_ratio",
        ],
    )
)
yt_points_ratio = (
    alt.Chart(top100_df)
    .mark_line(color="orange", point=True)
    .encode(
        x=alt.X("referral_rank").sort("-y"),
        y=alt.Y("yt_ratio:Q", title="yt_ratio", scale=alt.Scale(domain=[0, 1])),
        tooltip=[
            "referral_rank",
            "wallet_address",
            "total_referred_yt_wave",
            "yt_ratio",
        ],
    )
)
yt_points_chart = (
    alt.layer(yt_points_bar, yt_points_ratio)
    .resolve_scale(y="independent")
    .properties(
        title="total_referred_yt_wave and yt_ratio",
        width=chart_width,
        height=chart_height,
    )
)

referral_count_bar = (
    alt.Chart(top100_df)
    .mark_bar()
    .encode(
        #   x=alt.X('wallet_address').sort('-y'),
        x=alt.X("referral_rank").sort("-y"),
        y=alt.Y("total_referred_count"),
        tooltip=["referral_rank", "wallet_address", "total_referred_count"],
    )
)
referral_count_mean = (
    alt.Chart(top100_df)
    .mark_rule(color="red")
    .encode(y="mean(total_referred_count):Q", tooltip="mean(total_referred_count):Q")
)
referral_count_chart = (referral_count_bar + referral_count_mean).properties(
    title="referral_count", width=chart_width, height=chart_height
)

point_clipping = 40e6
referral_count_clipping = 20
old_min, old_max = 1 / referral_count_clipping, 1.0
new_min, new_max = 0.5, 1.0

top100_df = (
    top100_df.with_columns(
        # clip at 40M points (2x mean)
        pl.col("total_referred_wave")
        .clip(upper_bound=point_clipping)
        .alias("total_referred_wave_clipped"),
        # scaling for referral count
        (
            (pl.col("total_referred_count").clip(upper_bound=referral_count_clipping))
            / (pl.lit(referral_count_clipping))
        ).alias("total_referred_scaling"),
    )
    .with_columns(
        (
            new_min
            + (pl.col("total_referred_scaling") - old_min)
            * (new_max - new_min)
            / (old_max - old_min)
        ).alias("total_referred_scaling")
    )
    .with_columns(
        # scale the total_referred_wave by the referral count scaling
        (pl.col("total_referred_wave") * pl.col("total_referred_scaling")).alias(
            "total_referred_wave_scaled"
        ),
        # scale the total_referred_wave_clipped by the referral count scaling
        (
            pl.col("total_referred_wave_clipped") * pl.col("total_referred_scaling")
        ).alias("total_referred_wave_clipped_scaled"),
    )
)

total_referred = top100_df["total_referred_wave"].sum()
total_referred_clipped = top100_df["total_referred_wave_clipped"].sum()
total_referred_scaled = top100_df["total_referred_wave_scaled"].sum()
total_referred_clipped_scaled = top100_df["total_referred_wave_clipped_scaled"].sum()

top100_df = top100_df.with_columns(
    # normal linear airdrop allocation
    (pl.col("total_referred_wave") / total_referred * airdrop_amount).alias(
        "linear_airdrop_allocation"
    ),
    # linear airdrop allocation clipped at 40M points
    (
        pl.col("total_referred_wave_clipped") / total_referred_clipped * airdrop_amount
    ).alias("linear_airdrop_allocation_clipped"),
    # linear airdrop allocation scaled by referral count
    (
        pl.col("total_referred_wave_scaled") / total_referred_scaled * airdrop_amount
    ).alias("linear_airdrop_allocation_scaled"),
    # linear airdrop allocation clipped at 40M points scaled by referral count
    (
        pl.col("total_referred_wave_clipped_scaled")
        / total_referred_clipped_scaled
        * airdrop_amount
    ).alias("linear_airdrop_allocation_clipped_scaled"),
)

# Define the allocation types and their corresponding columns/titles
allocation_types = [
    {
        "column": "linear_airdrop_allocation",
        "title": "linear airdrop allocation on total_referred_wave",
    },
    {
        "column": "linear_airdrop_allocation_clipped",
        "title": "linear airdrop allocation on total_referred_wave clipped at 40M points",
    },
    {
        "column": "linear_airdrop_allocation_scaled",
        "title": "linear airdrop allocation penalized by 2.5% for each referral less than 20",
    },
    {
        "column": "linear_airdrop_allocation_clipped_scaled",
        "title": "linear airdrop allocation clipped at 40M points scaled by referral count and penalized by 2.5%",
    },
]


color_scale = alt.Scale(
    domain=[alloc["title"] for alloc in allocation_types],
    range=["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728"],
)

# Generate charts in a loop
airdrop_charts = []
for idx, alloc in enumerate(allocation_types):
    chart = (
        alt.Chart(top100_df)
        .mark_bar(color=color_scale.range[idx])
        .encode(
            x=alt.X("referral_rank").sort("-y"),
            y=alt.Y(alloc["column"]),
            tooltip=["referral_rank", "wallet_address", alloc["column"]],
        )
        .properties(
            title=alloc["title"],
            width=chart_width,
            height=chart_height,
        )
    )
    airdrop_charts.append(chart)

# plotting all 4 airdrop allocations as line charts in a single canvas
line_charts = []
for alloc in allocation_types:
    line = (
        alt.Chart(top100_df)
        .mark_line(point=True)
        .encode(
            x=alt.X("referral_rank", title="Referral Rank"),
            y=alt.Y(alloc["column"], title="Airdrop Allocation"),
            color=alt.value(None),  # We'll set color below
            tooltip=["referral_rank", "wallet_address", alloc["column"]],
        )
        .properties(title=alloc["title"])
    ).encode(color=alt.value(None))
    # Add a label column for legend
    line = line.transform_calculate(alloc_label=f'"{alloc["title"]}"').encode(
        color=alt.Color("alloc_label:N", scale=color_scale, title="Allocation Type")
    )
    line_charts.append(line)

all_lines_chart = alt.layer(*line_charts).properties(
    title="Airdrop Allocations (Top 100 Referrals)",
    width=chart_width * 2,
    height=chart_height * 2,
)

(
    linear_airdrop_chart,
    linear_airdrop_clipped_chart,
    linear_airdrop_scaled_chart,
    linear_airdrop_clipped_scaled_chart,
) = airdrop_charts

combined_grid = alt.vconcat(
    alt.hconcat(points_chart, referral_count_chart),
    alt.hconcat(linear_airdrop_chart, linear_airdrop_clipped_chart),
    alt.hconcat(linear_airdrop_scaled_chart, linear_airdrop_clipped_scaled_chart),
    alt.hconcat(yt_points_chart),
    alt.hconcat(all_lines_chart),
).resolve_axis(x="independent", y="independent")

combined_grid.save("analysis/referral_top100/linear_airdrop_top100_referrals.html")
top100_df.sort("referral_rank").write_csv(
    "analysis/referral_top100/top100_referral.csv"
)
