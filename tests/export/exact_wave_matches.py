#!/usr/bin/env python3
"""
Exact Wave Column Matches Analysis

Checks how many addresses have exactly matching wave values between
current and backup CSV files. Ignores floating-point precision -
requires perfect matches only.

Usage: python tests/export/exact_wave_matches.py
"""

import sys
from pathlib import Path
import polars as pl

# Add the project root to the path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))


def analyze_exact_matches():
    """Analyze exact wave column matches between current and backup files."""
    export_dir = project_root / "export"
    current_csv = export_dir / "final_distributed_summary.csv"
    backup_csv = export_dir / "backup" / "final_distributed_summary.csv"

    print("EXACT WAVE COLUMN MATCHES ANALYSIS")
    print("=" * 50)
    print("Requirement: Values must match EXACTLY (no tolerance for differences)")
    print(f"Current CSV: {current_csv}")
    print(f"Backup CSV:  {backup_csv}")

    # Load both files
    current_df = pl.read_csv(current_csv, infer_schema_length=0)
    backup_df = pl.read_csv(backup_csv, infer_schema_length=0)

    # Join on common addresses only
    merged = current_df.join(
        backup_df.select(
            [
                "wallet_address",
                "defi_wave",
                "referral_bonus_wave",
                "referral_code_bonus_wave",
                "community_bonus_wave",
                "total_wave",
            ]
        ),
        on="wallet_address",
        suffix="_backup",
    )

    total_common_addresses = merged.height
    print(f"\nTotal addresses in both files: {total_common_addresses:,}")

    wave_columns = [
        ("defi_wave", "DeFi Wave"),
        ("referral_bonus_wave", "Referral Bonus Wave"),
        ("referral_code_bonus_wave", "Referral Code Bonus Wave"),
        ("community_bonus_wave", "Community Bonus Wave"),
        ("total_wave", "Total Wave"),
    ]

    print(f"\n📊 EXACT MATCHES BY COLUMN:")
    all_matches = {}

    for col, description in wave_columns:
        current_col = col
        backup_col = f"{col}_backup"

        # Count exact matches (handle null/empty values properly)
        # Convert to string for exact comparison to avoid floating point issues
        exact_matches = merged.filter(
            (pl.col(current_col).cast(pl.Utf8) == pl.col(backup_col).cast(pl.Utf8))
        ).height

        # Count differences
        differences = total_common_addresses - exact_matches
        match_percentage = (exact_matches / total_common_addresses) * 100

        all_matches[col] = exact_matches

        print(f"  • {description}:")
        print(f"    ✅ Exact matches: {exact_matches:,} ({match_percentage:.2f}%)")
        print(f"    ❌ Differences:   {differences:,}")

        if differences > 0 and differences <= 20:
            # Show the differing addresses if there are few enough
            diff_addresses = (
                merged.filter(
                    pl.col(current_col).cast(pl.Utf8)
                    != pl.col(backup_col).cast(pl.Utf8)
                )
                .select(["wallet_address", current_col, backup_col])
                .to_dicts()
            )

            print(f"    🔍 Differing addresses:")
            for i, addr_data in enumerate(diff_addresses):
                if i >= 10:  # Limit to first 10
                    print(f"       ... and {len(diff_addresses) - 10} more")
                    break
                addr = addr_data["wallet_address"]
                current_val = addr_data[current_col]
                backup_val = addr_data[backup_col]
                diff = float(current_val or 0) - float(backup_val or 0)
                print(
                    f"       {addr[:10]}... Current: {current_val}, Backup: {backup_val} (diff: {diff:+.10f})"
                )
        print()

    # Find addresses that match on ALL wave columns
    all_wave_match_filter = pl.lit(True)
    for col, _ in wave_columns:
        current_col = col
        backup_col = f"{col}_backup"
        all_wave_match_filter = all_wave_match_filter & (
            pl.col(current_col).cast(pl.Utf8) == pl.col(backup_col).cast(pl.Utf8)
        )

    all_wave_matches = merged.filter(all_wave_match_filter).height
    all_wave_match_percentage = (all_wave_matches / total_common_addresses) * 100

    print(f"🎯 SUMMARY - ADDRESSES WITH ALL WAVE COLUMNS MATCHING:")
    print(
        f"  ✅ Perfect matches (all 5 columns): {all_wave_matches:,} ({all_wave_match_percentage:.2f}%)"
    )
    print(
        f"  ❌ Has any differences:             {total_common_addresses - all_wave_matches:,}"
    )

    # Calculate how many columns match for addresses that don't have perfect matches
    if total_common_addresses - all_wave_matches > 0:
        print(f"\n📊 BREAKDOWN OF NON-PERFECT MATCHES:")

        non_perfect = merged.filter(~all_wave_match_filter)

        # Add a column that counts matches for each address
        match_counts = non_perfect.with_columns(
            [
                (
                    (
                        pl.col("defi_wave").cast(pl.Utf8)
                        == pl.col("defi_wave_backup").cast(pl.Utf8)
                    ).cast(pl.Int32)
                    + (
                        pl.col("referral_bonus_wave").cast(pl.Utf8)
                        == pl.col("referral_bonus_wave_backup").cast(pl.Utf8)
                    ).cast(pl.Int32)
                    + (
                        pl.col("referral_code_bonus_wave").cast(pl.Utf8)
                        == pl.col("referral_code_bonus_wave_backup").cast(pl.Utf8)
                    ).cast(pl.Int32)
                    + (
                        pl.col("community_bonus_wave").cast(pl.Utf8)
                        == pl.col("community_bonus_wave_backup").cast(pl.Utf8)
                    ).cast(pl.Int32)
                    + (
                        pl.col("total_wave").cast(pl.Utf8)
                        == pl.col("total_wave_backup").cast(pl.Utf8)
                    ).cast(pl.Int32)
                ).alias("match_count")
            ]
        )

        for num_matches in range(4, -1, -1):  # 4, 3, 2, 1, 0
            count_with_n_matches = match_counts.filter(
                pl.col("match_count") == num_matches
            ).height

            if count_with_n_matches > 0:
                print(
                    f"  • {num_matches} columns match: {count_with_n_matches:,} addresses"
                )

    print(f"\n🏆 FINAL RESULT:")
    print(
        f"  Addresses with EXACT wave column matches: {all_wave_matches:,} out of {total_common_addresses:,}"
    )
    print(f"  Match rate: {all_wave_match_percentage:.2f}%")


if __name__ == "__main__":
    analyze_exact_matches()
