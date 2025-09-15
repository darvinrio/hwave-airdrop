import polars as pl
import altair as alt

from analysis.mod_chart.plots.p20count import plot_20count
from analysis.mod_chart.plots.p2min import plot_2min
from analysis.mod_chart.plots.p40m import plot_40m


# export PYTHONPATH=$PYTHONPATH:$(pwd)


dist_df = pl.read_csv("export/final_distributed_summary.csv", infer_schema_length=0)
# cols:
# wallet_address,is_sybil,sybil_reason,yt_defi_wave,defi_wave,bonus_eligible_defi_wave,referrer_address,referral_code,own_referral_code,total_referred_wave,total_referred_count,referral_bonus_wave,referral_code_bonus_wave,referral_rank,community_multiplier,metadata_ids,community_bonus_wave,total_wave,hwhype_bonus_eligibility,eligible_hype_invariant,top100_referral_bonus_wave,defi_hwave_wei,hwhype_bonus_hwave_wei,referral_bonus_hwave_wei,total_hwave_wei

# plot_40m(dist_df)
# plot_20count(dist_df)
plot_2min(dist_df)
