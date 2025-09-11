import polars as pl

TEST_WALLET = "0xeD2e61C9F78bC1c764153E7112a2a6f51EBE8CfD".lower()
TEST_WALLET = "0x3e8734Ec146C981E3eD1f6b582D447DDE701d90c".lower()
TEST_WALLET = "0xfee2d4498085581dde097b9924e4e3544682d767".lower()

THRESHOLD = 0.001

yonas_df = pl.read_csv("export/final_distributed_summary.csv", infer_schema_length=0)
callan_df = pl.read_csv("others_allocs/src/callan.csv", infer_schema_length=0)
nam_df = pl.read_csv("others_allocs/src/nampham.csv", infer_schema_length=0)

print("yonas shape:", yonas_df.shape)
print("callan shape:", callan_df.shape)
print("nam shape:", nam_df.shape)
print()


yonas_df = yonas_df.select(
    pl.col("wallet_address").str.to_lowercase().alias("wallet"),
    pl.col("defi_wave").cast(pl.Decimal(None, 6)).alias("defi_wave_points_yonas"),
    pl.col("total_wave").cast(pl.Decimal(None, 6)).alias("total_wave_yonas"),
)
cal_cols = [
    "baseWave",
    "communityBonus",
    "referrerBonus",
    "referralCodeBonus",
    "flatBonus",
]
callan_df = (
    callan_df.cast({col: pl.Decimal(None, 6) for col in cal_cols})
    .with_columns(pl.sum_horizontal(cal_cols).alias("total_wave"))
    .select(
        pl.col("account").str.to_lowercase().alias("wallet"),
        pl.col("baseWave").alias("defi_wave_points_callan"),
        pl.col("total_wave").alias("total_wave_callan"),
    )
)
nam_df = nam_df.with_columns(
    (
        pl.col("base_points").cast(pl.Decimal(None, 6))
        - pl.col("pendle_yt_cut_points").cast(pl.Decimal(None, 6))
    ).alias("post_yt_cut_points")
).select(
    pl.col("address").str.to_lowercase().alias("wallet"),
    pl.col("post_yt_cut_points").alias("defi_wave_points_nam"),
    pl.col("defi_points").cast(pl.Decimal(None, 6)).alias("total_wave_nam"),
)

print("yonas", yonas_df.filter(pl.col("wallet") == TEST_WALLET).head())
print("callan", callan_df.filter(pl.col("wallet") == TEST_WALLET).head())
print("nam", nam_df.filter(pl.col("wallet") == TEST_WALLET).head())

merged_df = (
    yonas_df.join(callan_df, on="wallet", suffix="_callan", how="left")
    .join(nam_df, on="wallet", suffix="_nam", how="left")
    .with_columns(
        (pl.col("defi_wave_points_yonas") - pl.col("defi_wave_points_callan")).alias(
            "defi_wave_points_diff_yonas_callan"
        ),
        (pl.col("total_wave_yonas") - pl.col("total_wave_callan")).alias(
            "total_wave_diff_yonas_callan"
        ),
        (pl.col("defi_wave_points_yonas") - pl.col("defi_wave_points_nam")).alias(
            "defi_wave_points_diff_yonas_nam"
        ),
        (pl.col("total_wave_yonas") - pl.col("total_wave_nam")).alias(
            "total_wave_diff_yonas_nam"
        ),
    )
    .select(
        pl.col("wallet"),
        pl.col("defi_wave_points_diff_yonas_callan"),
        pl.col("total_wave_diff_yonas_callan"),
        pl.col("defi_wave_points_diff_yonas_nam"),
        pl.col("total_wave_diff_yonas_nam"),
    )
)
print(merged_df.head())

diff_cols = [
    "defi_wave_points_diff_yonas_callan",
    "total_wave_diff_yonas_callan",
    "defi_wave_points_diff_yonas_nam",
    "total_wave_diff_yonas_nam",
]

print("Diff stats:")
for col in diff_cols:
    col_series = merged_df.select(pl.col(col))
    print("non zero ", col, " count: ", col_series.filter(pl.col(col) != 0).shape[0])
    print(
        f"threshold {THRESHOLD} ",
        col,
        " count: ",
        col_series.filter(pl.col(col).abs() > THRESHOLD).shape[0],
    )

# diff_agg_df = merged_df.group_by(pl.lit(0)).agg(
#     pl.col("defi_wave_points_diff_yonas_callan").sum().alias("defi_wave_points_diff_yonas_callan_sum"),
#     pl.col("total_wave_diff_yonas_callan").sum().alias("total_wave_diff_yonas_callan_sum"),
#     pl.col("defi_wave_points_diff_yonas_nam").sum().alias("defi_wave_points_diff_yonas_nam_sum"),
#     pl.col("total_wave_diff_yonas_nam").sum().alias("total_wave_diff_yonas_nam_sum"),
# )
# print(diff_agg_df)
