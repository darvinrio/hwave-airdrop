import polars as pl
import os
import shutil
from datetime import datetime
from pathlib import Path

DECIMAL_PRECISION = 6

# Configuration
# TEST_WALLET = "0xeD2e61C9F78bC1c764153E7112a2a6f51EBE8CfD".lower()
# TEST_WALLET = "0x3e8734Ec146C981E3eD1f6b582D447DDE701d90c".lower()
# TEST_WALLET = "0xfee2d4498085581dde097b9924e4e3544682d767".lower()
# TEST_WALLET = "0x5d47e5d242a8f66a6286b0a2353868875f5d6068".lower()
# TEST_WALLET = "0x0F4f392E7Bf4be9fe6cC1B70120af1cF353e9747".lower()
# TEST_WALLET = "0x38e481367e0c50f4166ad2a1c9fde0e3c662cfba".lower()
TEST_WALLET = "0x2b5d00556e85323c363fd48325f38f718ce1642b".lower()

THRESHOLD = 0.000000
MAJOR_DIFF_THRESHOLD = 0.000009  # Consider differences > 1000 points as "major"
OUTPUT_DIR = "logs/point_comparison_logs"
TOTAL_ONLY = True  # Set to True to compare only total wave differences


# Initialize output directory
def setup_output_dir():
    """Setup and clean the output directory for error logs."""
    if os.path.exists(OUTPUT_DIR):
        shutil.rmtree(OUTPUT_DIR)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    print(f"Output directory initialized: {OUTPUT_DIR}")


def log_to_file(filename, content):
    """Write content to a log file in the output directory."""
    filepath = Path(OUTPUT_DIR) / filename
    with open(filepath, "w") as f:
        f.write(content)
    print(f"Log written: {filepath}")


def load_and_process_data():
    """Load and standardize all allocation datasets."""
    print("Loading datasets...")

    # Load raw data
    yonas_df = pl.read_csv(
        "export/final_distributed_summary.csv", infer_schema_length=0
    )
    callan_df = pl.read_csv("others_allocs/src/callan.csv", infer_schema_length=0)
    nam_df = pl.read_csv("others_allocs/src/nampham.csv", infer_schema_length=0)

    print(
        f"Raw shapes - Yonas: {yonas_df.shape}, Callan: {callan_df.shape}, Nam: {nam_df.shape}"
    )

    # Process Yonas (reference)
    yonas_processed = yonas_df.select(
        pl.col("wallet_address").str.to_lowercase().alias("wallet"),
        # pl.col("defi_wave").cast(pl.Decimal(None,DECIMAL_PRECISION)).alias("defi_wave_points"),
        pl.col("bonus_eligible_defi_wave")
        .cast(pl.Decimal(None, DECIMAL_PRECISION))
        .alias("defi_wave_points"),
        pl.col("total_wave")
        .cast(pl.Decimal(None, DECIMAL_PRECISION))
        .alias("total_wave_points"),
    ).filter(
        pl.col("total_wave_points") > 0
    )  # Exclude zero allocations

    # Process Callan
    cal_cols = [
        "adjustedBasePoints",
        "communityBonus",
        "referrerPointsBonus",
        "codeUsagePointsBonus",
        "flatBonus",
    ]
    callan_processed = (
        callan_df.cast({col: pl.Decimal(None, DECIMAL_PRECISION) for col in cal_cols})
        .with_columns(pl.sum_horizontal(cal_cols).alias("total_wave_points"))
        .select(
            pl.col("account").str.to_lowercase().alias("wallet"),
            pl.col("adjustedBasePoints").alias("defi_wave_points"),
            pl.col("total_wave_points"),
        )
        .filter(pl.col("total_wave_points") > 0)  # Exclude zero allocations
    )

    # Process Nam
    nam_processed = (
        nam_df.with_columns(
            (
                pl.col("base_points").cast(pl.Decimal(None, DECIMAL_PRECISION))
                - pl.col("pendle_yt_cut_points").cast(
                    pl.Decimal(None, DECIMAL_PRECISION)
                )
            ).alias("defi_wave_points")
        )
        .select(
            pl.col("address").str.to_lowercase().alias("wallet"),
            pl.col("defi_wave_points"),
            pl.col("defi_points")
            .cast(pl.Decimal(None, DECIMAL_PRECISION))
            .alias("total_wave_points"),
        )
        .filter(pl.col("total_wave_points") > 0)
    )  # Exclude zero allocations

    print(
        f"Processed shapes - Yonas: {yonas_processed.shape}, Callan: {callan_processed.shape}, Nam: {nam_processed.shape}"
    )

    return yonas_processed, callan_processed, nam_processed


def analyze_wallet_overlap(yonas_df, callan_df, nam_df):
    """Analyze wallet overlaps and missing wallets."""
    print("\n=== WALLET OVERLAP ANALYSIS ===")

    yonas_wallets = set(yonas_df.select("wallet").to_series().to_list())
    callan_wallets = set(callan_df.select("wallet").to_series().to_list())
    nam_wallets = set(nam_df.select("wallet").to_series().to_list())

    # Missing wallets analysis
    missing_in_callan = yonas_wallets - callan_wallets
    missing_in_nam = yonas_wallets - nam_wallets
    extra_in_callan = callan_wallets - yonas_wallets
    extra_in_nam = nam_wallets - yonas_wallets

    # Log missing wallets with their allocations
    if missing_in_callan:
        missing_callan_data = yonas_df.filter(
            pl.col("wallet").is_in(list(missing_in_callan))
        )
        content = f"MISSING WALLETS IN CALLAN ({len(missing_in_callan)} wallets)\n"
        content += "=" * 50 + "\n\n"
        for row in missing_callan_data.to_dicts():
            content += f"Wallet: {row['wallet']}\n"
            content += f"  DeFi Wave Points: {row['defi_wave_points']}\n"
            content += f"  Total Wave Points: {row['total_wave_points']}\n\n"
        log_to_file("missing_wallets_callan.txt", content)

    if missing_in_nam:
        missing_nam_data = yonas_df.filter(pl.col("wallet").is_in(list(missing_in_nam)))
        content = f"MISSING WALLETS IN NAM ({len(missing_in_nam)} wallets)\n"
        content += "=" * 50 + "\n\n"
        for row in missing_nam_data.to_dicts():
            content += f"Wallet: {row['wallet']}\n"
            content += f"  DeFi Wave Points: {row['defi_wave_points']}\n"
            content += f"  Total Wave Points: {row['total_wave_points']}\n\n"
        log_to_file("missing_wallets_nam.txt", content)

    # Log extra wallets
    if extra_in_callan:
        extra_callan_data = callan_df.filter(
            pl.col("wallet").is_in(list(extra_in_callan))
        )
        content = f"EXTRA WALLETS IN CALLAN ({len(extra_in_callan)} wallets)\n"
        content += "=" * 50 + "\n\n"
        for row in extra_callan_data.to_dicts():
            content += f"Wallet: {row['wallet']}\n"
            content += f"  DeFi Wave Points: {row['defi_wave_points']}\n"
            content += f"  Total Wave Points: {row['total_wave_points']}\n\n"
        log_to_file("extra_wallets_callan.txt", content)

    if extra_in_nam:
        extra_nam_data = nam_df.filter(pl.col("wallet").is_in(list(extra_in_nam)))
        content = f"EXTRA WALLETS IN NAM ({len(extra_in_nam)} wallets)\n"
        content += "=" * 50 + "\n\n"
        for row in extra_nam_data.to_dicts():
            content += f"Wallet: {row['wallet']}\n"
            content += f"  DeFi Wave Points: {row['defi_wave_points']}\n"
            content += f"  Total Wave Points: {row['total_wave_points']}\n\n"
        log_to_file("extra_wallets_nam.txt", content)

    # Summary
    summary = f"""WALLET OVERLAP SUMMARY
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

Dataset Sizes:
- Yonas (reference):  {len(yonas_wallets):,} wallets
- Callan:             {len(callan_wallets):,} wallets  
- Nam:                {len(nam_wallets):,} wallets

Missing Wallets:
- Missing in Callan:  {len(missing_in_callan):,} wallets
- Missing in Nam:     {len(missing_in_nam):,} wallets

Extra Wallets:
- Extra in Callan:    {len(extra_in_callan):,} wallets
- Extra in Nam:       {len(extra_in_nam):,} wallets

Overlap:
- Yonas ∩ Callan:     {len(yonas_wallets & callan_wallets):,} wallets
- Yonas ∩ Nam:        {len(yonas_wallets & nam_wallets):,} wallets
"""
    log_to_file("overlap_summary.txt", summary)
    print(summary)


def analyze_differences(yonas_df, callan_df, nam_df):
    """Analyze differences between allocations."""
    print("\n=== DIFFERENCE ANALYSIS ===")

    # Merge datasets for comparison
    merged_yc = yonas_df.join(callan_df, on="wallet", suffix="_callan", how="inner")
    merged_yn = yonas_df.join(nam_df, on="wallet", suffix="_nam", how="inner")

    # Calculate differences
    yc_diffs = merged_yc.with_columns(
        (pl.col("defi_wave_points") - pl.col("defi_wave_points_callan")).alias(
            "defi_diff"
        ),
        (pl.col("total_wave_points") - pl.col("total_wave_points_callan")).alias(
            "total_diff"
        ),
    )

    yn_diffs = merged_yn.with_columns(
        (pl.col("defi_wave_points") - pl.col("defi_wave_points_nam")).alias(
            "defi_diff"
        ),
        (pl.col("total_wave_points") - pl.col("total_wave_points_nam")).alias(
            "total_diff"
        ),
    )

    # Analyze Yonas vs Callan differences
    analyze_comparison_pair(yc_diffs, "yonas", "callan", yonas_df, callan_df)

    # Analyze Yonas vs Nam differences
    analyze_comparison_pair(yn_diffs, "yonas", "nam", yonas_df, nam_df)


def analyze_comparison_pair(diff_df, ref_name, comp_name, ref_df, comp_df):
    """Analyze differences between a pair of datasets."""

    # Filter significant differences based on TOTAL_ONLY setting
    if TOTAL_ONLY:
        threshold_diffs = diff_df.filter(pl.col("total_diff").abs() > THRESHOLD)
        major_diffs = diff_df.filter(pl.col("total_diff").abs() > MAJOR_DIFF_THRESHOLD)
        comparison_type = "TOTAL ONLY"
    else:
        threshold_diffs = diff_df.filter(
            (pl.col("defi_diff").abs() > THRESHOLD)
            | (pl.col("total_diff").abs() > THRESHOLD)
        )
        major_diffs = diff_df.filter(
            (pl.col("defi_diff").abs() > MAJOR_DIFF_THRESHOLD)
            | (pl.col("total_diff").abs() > MAJOR_DIFF_THRESHOLD)
        )
        comparison_type = "FULL"

    # Log threshold differences
    if threshold_diffs.height > 0:
        content = f"THRESHOLD DIFFERENCES ({comparison_type}): {ref_name.upper()} vs {comp_name.upper()}\n"
        content += f"Threshold: {THRESHOLD}, Found: {threshold_diffs.height} wallets\n"
        content += "=" * 60 + "\n\n"

        for row in threshold_diffs.to_dicts():
            content += f"Wallet: {row['wallet']}\n"
            if not TOTAL_ONLY:
                content += f"  {ref_name.title()} DeFi: {row['defi_wave_points']}\n"
                content += f"  {comp_name.title()} DeFi: {row[f'defi_wave_points_{comp_name}']}\n"
                content += f"  DeFi Diff: {row['defi_diff']}\n"
            content += f"  {ref_name.title()} Total: {row['total_wave_points']}\n"
            content += f"  {comp_name.title()} Total: {row[f'total_wave_points_{comp_name}']}\n"
            content += f"  Total Diff: {row['total_diff']}\n"
            content += "-" * 40 + "\n"

        log_to_file(f"threshold_diffs_{ref_name}_vs_{comp_name}.txt", content)

    # Log major differences
    if major_diffs.height > 0:
        content = f"MAJOR DIFFERENCES ({comparison_type}): {ref_name.upper()} vs {comp_name.upper()}\n"
        content += f"Major Threshold: {MAJOR_DIFF_THRESHOLD}, Found: {major_diffs.height} wallets\n"
        content += "=" * 60 + "\n\n"

        for row in major_diffs.to_dicts():
            content += f"Wallet: {row['wallet']}\n"
            if not TOTAL_ONLY:
                content += f"  {ref_name.title()} DeFi: {row['defi_wave_points']}\n"
                content += f"  {comp_name.title()} DeFi: {row[f'defi_wave_points_{comp_name}']}\n"
                content += f"  DeFi Diff: {row['defi_diff']}\n"
            content += f"  {ref_name.title()} Total: {row['total_wave_points']}\n"
            content += f"  {comp_name.title()} Total: {row[f'total_wave_points_{comp_name}']}\n"
            content += f"  Total Diff: {row['total_diff']}\n"
            content += "-" * 40 + "\n"

        log_to_file(f"major_diffs_{ref_name}_vs_{comp_name}.txt", content)

    # Statistics summary
    stats = f"""DIFFERENCE STATISTICS ({comparison_type}): {ref_name.upper()} vs {comp_name.upper()}
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

Common Wallets: {diff_df.height:,}

Difference Counts:"""

    if TOTAL_ONLY:
        stats += f"""
- Any difference (total):    {diff_df.filter(pl.col('total_diff') != 0).height:,}
- Threshold+ (total):        {diff_df.filter(pl.col('total_diff').abs() > THRESHOLD).height:,}
- Major (total):             {diff_df.filter(pl.col('total_diff').abs() > MAJOR_DIFF_THRESHOLD).height:,}"""
    else:
        stats += f"""
- Any difference (defi):     {diff_df.filter(pl.col('defi_diff') != 0).height:,}
- Any difference (total):    {diff_df.filter(pl.col('total_diff') != 0).height:,}
- Threshold+ (defi):         {diff_df.filter(pl.col('defi_diff').abs() > THRESHOLD).height:,}
- Threshold+ (total):        {diff_df.filter(pl.col('total_diff').abs() > THRESHOLD).height:,}
- Major (defi):              {diff_df.filter(pl.col('defi_diff').abs() > MAJOR_DIFF_THRESHOLD).height:,}
- Major (total):             {diff_df.filter(pl.col('total_diff').abs() > MAJOR_DIFF_THRESHOLD).height:,}"""

    stats += f"""

Aggregate Differences:"""

    if TOTAL_ONLY:
        stats += f"""
- Total Wave Diff:           {diff_df.select(pl.col('total_diff').sum()).item()}"""
    else:
        stats += f"""
- Total DeFi Diff:           {diff_df.select(pl.col('defi_diff').sum()).item()}
- Total Wave Diff:           {diff_df.select(pl.col('total_diff').sum()).item()}"""

    stats += f"""

Max Absolute Differences:"""

    if TOTAL_ONLY:
        stats += f"""
- Max Total Diff:            {diff_df.select(pl.col('total_diff').abs().max()).item()}"""
    else:
        stats += f"""
- Max DeFi Diff:             {diff_df.select(pl.col('defi_diff').abs().max()).item()}
- Max Total Diff:            {diff_df.select(pl.col('total_diff').abs().max()).item()}"""

    log_to_file(f"stats_{ref_name}_vs_{comp_name}.txt", stats)
    print(f"\n{ref_name.title()} vs {comp_name.title()} ({comparison_type}):")
    print(f"  Threshold differences: {threshold_diffs.height}")
    print(f"  Major differences: {major_diffs.height}")


def main():
    """Main comparison analysis."""
    print("ALLOCATION COMPARISON SUITE")
    print("=" * 50)

    # Setup
    setup_output_dir()

    # Load data
    yonas_df, callan_df, nam_df = load_and_process_data()

    # Test wallet check
    print(f"\nTest wallet ({TEST_WALLET}):")
    print("Yonas:", yonas_df.filter(pl.col("wallet") == TEST_WALLET))
    print("Callan:", callan_df.filter(pl.col("wallet") == TEST_WALLET))
    print("Nam:", nam_df.filter(pl.col("wallet") == TEST_WALLET))

    # Analysis
    analyze_wallet_overlap(yonas_df, callan_df, nam_df)
    analyze_differences(yonas_df, callan_df, nam_df)

    print(f"\n✅ Analysis complete! Check {OUTPUT_DIR} for detailed logs.")


if __name__ == "__main__":
    main()
