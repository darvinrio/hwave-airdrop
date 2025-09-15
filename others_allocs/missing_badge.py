import polars as pl

nam_df = pl.read_csv("others_allocs/src/badge_comparison.csv")
# missing_df = nam_df.filter(pl.col("missing_in_nam").is_not_null())
missing_df = nam_df.filter(pl.col("missing_in_yonas").is_not_null())
missing_df = missing_df.select("address", "missing_in_yonas")
missing_df.write_csv("others_allocs/yonas_missing_badge.csv")
print(missing_df)


# missing in nam
# 0x58ea4953f07A23232Ff6FdFcE008BBfE010f801c - hlnames
# 0x38e481367E0c50f4166AD2A1C9fde0E3c662CFBa - defiwhale extra

# missing in yonas
