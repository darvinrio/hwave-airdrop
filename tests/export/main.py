import polars as pl
import json

export_df = pl.read_csv("export/final_distributed_summary.csv", infer_schema_length=0)
# cols: 
# wallet_address,is_sybil,sybil_reason,yt_defi_wave,defi_wave,bonus_eligible_defi_wave,referrer_address,referral_code,own_referral_code,total_referred_wave,total_referred_count,referral_bonus_wave,referral_code_bonus_wave,referral_rank,community_multiplier,metadata_ids,community_bonus_wave,total_wave,hwhype_bonus_eligibility,eligible_hype_invariant,defi_hwave_wei,hwhype_bonus_hwave_wei,referral_bonus_hwave_wei,total_hwave_wei

cols = [
    "defi_hwave_wei",
    "hwhype_bonus_hwave_wei",
    "referral_bonus_hwave_wei",
    "total_hwave_wei",
]

print("polars summing")
for col in cols:
    print(col, export_df.select(col).cast(pl.Decimal(38, 0)).sum())
    
print("list summing")
for col in cols:
    print(col, sum(int(x) for x in export_df.select(col).to_series().to_list()))
# print(export_df.select("total_hwave_wei").cast(pl.Decimal(38, 0)).sum())

print("last digit summing")
for col in cols:
    t_df = export_df.select(col)
    t_df = t_df.with_columns(pl.col(col).str.slice(-1).cast(pl.UInt64).alias("last_digit"))
    # print(t_df)
    print(col, t_df.select("last_digit").sum())
    
    
print("json summing")
with open("export/leaves_summary.json", "r") as f:
    leaves_data = json.load(f)
total_wei = sum(leaf["wei_value"] for leaf in leaves_data["leaves"])
print("Total wei_value in leaves:", total_wei)

print("json last digit summing")
last_digit_sum = sum(int(str(leaf["wei_value"])[-1]) for leaf in leaves_data["leaves"])
print("Total last digit sum in leaves:", last_digit_sum)


