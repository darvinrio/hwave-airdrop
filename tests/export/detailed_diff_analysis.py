#!/usr/bin/env python3
"""
Detailed CSV Differences Analysis

Provides a more detailed breakdown of specific differences between
current and backup CSV files, focusing on individual address changes.

Usage: python tests/export/detailed_diff_analysis.py
"""

import sys
from pathlib import Path
import polars as pl

# Add the project root to the path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))


def analyze_differences():
    """Analyze and report detailed differences."""
    export_dir = project_root / "export"
    current_csv = export_dir / "final_distributed_summary.csv"
    backup_csv = export_dir / "backup" / "final_distributed_summary.csv"

    print("DETAILED CSV DIFFERENCES ANALYSIS")
    print("=" * 50)

    # Load both files
    current_df = pl.read_csv(current_csv, infer_schema_length=0)
    backup_df = pl.read_csv(backup_csv, infer_schema_length=0)

    print(f"Current CSV: {current_df.height:,} rows")
    print(f"Backup CSV:  {backup_df.height:,} rows")

    # Find addresses only in each file
    current_addresses = set(current_df.select("wallet_address").to_series().to_list())
    backup_addresses = set(backup_df.select("wallet_address").to_series().to_list())

    only_in_current = current_addresses - backup_addresses
    only_in_backup = backup_addresses - current_addresses
    common_addresses = current_addresses & backup_addresses

    print(f"\n📊 ADDRESS CHANGES:")
    print(f"  • New addresses (current only): {len(only_in_current)}")
    print(f"  • Removed addresses (backup only): {len(only_in_backup)}")
    print(f"  • Common addresses: {len(common_addresses):,}")

    if only_in_current:
        print(f"\n🆕 NEW ADDRESSES:")
        for addr in only_in_current:
            addr_data = current_df.filter(pl.col("wallet_address") == addr).to_dicts()[
                0
            ]
            total_hwave = int(addr_data["total_hwave_wei"]) / 10**18
            print(f"  • {addr}: {total_hwave:.6f} HWAVE total")

    if only_in_backup:
        print(f"\n🗑️  REMOVED ADDRESSES:")
        for addr in only_in_backup:
            addr_data = backup_df.filter(pl.col("wallet_address") == addr).to_dicts()[0]
            total_hwave = int(addr_data["total_hwave_wei"]) / 10**18
            print(f"  • {addr}: {total_hwave:.6f} HWAVE total")

    # Analyze changes in common addresses
    print(f"\n🔄 ALLOCATION CHANGES IN COMMON ADDRESSES:")

    # Join on common addresses for detailed comparison
    merged = current_df.join(
        backup_df.select(
            [
                "wallet_address",
                "defi_hwave_wei",
                "hwhype_bonus_hwave_wei",
                "referral_bonus_hwave_wei",
                "total_hwave_wei",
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

    # Calculate differences
    analysis_df = merged.with_columns(
        [
            (
                pl.col("defi_hwave_wei").cast(pl.Decimal(38, 0))
                - pl.col("defi_hwave_wei_backup").cast(pl.Decimal(38, 0))
            ).alias("defi_diff"),
            (
                pl.col("hwhype_bonus_hwave_wei").cast(pl.Decimal(38, 0))
                - pl.col("hwhype_bonus_hwave_wei_backup").cast(pl.Decimal(38, 0))
            ).alias("hwhype_diff"),
            (
                pl.col("referral_bonus_hwave_wei").cast(pl.Decimal(38, 0))
                - pl.col("referral_bonus_hwave_wei_backup").cast(pl.Decimal(38, 0))
            ).alias("referral_diff"),
            (
                pl.col("total_hwave_wei").cast(pl.Decimal(38, 0))
                - pl.col("total_hwave_wei_backup").cast(pl.Decimal(38, 0))
            ).alias("total_diff"),
            # Wave column differences
            (
                pl.col("defi_wave").cast(pl.Decimal(None, 6))
                - pl.col("defi_wave_backup").cast(pl.Decimal(None, 6))
            ).alias("defi_wave_diff"),
            (
                pl.col("referral_bonus_wave").cast(pl.Decimal(None, 6))
                - pl.col("referral_bonus_wave_backup").cast(pl.Decimal(None, 6))
            ).alias("referral_wave_diff"),
            (
                pl.col("referral_code_bonus_wave").cast(pl.Decimal(None, 6))
                - pl.col("referral_code_bonus_wave_backup").cast(pl.Decimal(None, 6))
            ).alias("referral_code_wave_diff"),
            (
                pl.col("community_bonus_wave").cast(pl.Decimal(None, 6))
                - pl.col("community_bonus_wave_backup").cast(pl.Decimal(None, 6))
            ).alias("community_wave_diff"),
            (
                pl.col("total_wave").cast(pl.Decimal(None, 6))
                - pl.col("total_wave_backup").cast(pl.Decimal(None, 6))
            ).alias("total_wave_diff"),
        ]
    )

    # Find addresses with any changes
    changed_addresses = analysis_df.filter(
        (pl.col("defi_diff") != 0)
        | (pl.col("hwhype_diff") != 0)
        | (pl.col("referral_diff") != 0)
        | (pl.col("total_diff") != 0)
        | (pl.col("defi_wave_diff").abs() > 1e-10)
        | (pl.col("referral_wave_diff").abs() > 1e-10)
        | (pl.col("referral_code_wave_diff").abs() > 1e-10)
        | (pl.col("community_wave_diff").abs() > 1e-10)
        | (pl.col("total_wave_diff").abs() > 1e-10)
    )

    print(f"  • Addresses with changes: {changed_addresses.height:,}")

    if changed_addresses.height > 0:
        # Show top 10 changes by absolute total difference
        top_changes = (
            changed_addresses.with_columns(
                [pl.col("total_diff").abs().alias("abs_total_diff")]
            )
            .sort("abs_total_diff", descending=True)
            .head(10)
        )

        print(f"\n📈 TOP 10 ALLOCATION CHANGES (by absolute total difference):")
        for i, row in enumerate(top_changes.to_dicts(), 1):
            addr = row["wallet_address"]
            defi_diff = int(row["defi_diff"]) / 10**18
            hwhype_diff = int(row["hwhype_diff"]) / 10**18
            referral_diff = int(row["referral_diff"]) / 10**18
            total_diff = int(row["total_diff"]) / 10**18

            # Wave differences
            defi_wave_diff = float(row["defi_wave_diff"])
            referral_wave_diff = float(row["referral_wave_diff"])
            referral_code_wave_diff = float(row["referral_code_wave_diff"])
            community_wave_diff = float(row["community_wave_diff"])
            total_wave_diff = float(row["total_wave_diff"])

            print(f"  {i:2d}. {addr}")
            print(f"      HWAVE Total:     {total_diff:+15.6f} HWAVE")
            if defi_diff != 0:
                print(f"      HWAVE DeFi:     {defi_diff:+15.6f} HWAVE")
            if hwhype_diff != 0:
                print(f"      HWAVE HWHYPE:   {hwhype_diff:+15.6f} HWAVE")
            if referral_diff != 0:
                print(f"      HWAVE Referral: {referral_diff:+15.6f} HWAVE")

            # Show wave differences if significant
            if abs(total_wave_diff) > 1e-6:
                print(f"      WAVE Total:     {total_wave_diff:+15.6f} WAVE")
            if abs(defi_wave_diff) > 1e-6:
                print(f"      WAVE DeFi:      {defi_wave_diff:+15.6f} WAVE")
            if abs(referral_wave_diff) > 1e-6:
                print(f"      WAVE Referral:  {referral_wave_diff:+15.6f} WAVE")
            if abs(referral_code_wave_diff) > 1e-6:
                print(f"      WAVE Ref Code:  {referral_code_wave_diff:+15.6f} WAVE")
            if abs(community_wave_diff) > 1e-6:
                print(f"      WAVE Community: {community_wave_diff:+15.6f} WAVE")
            print()

        # Summary statistics
        total_defi_change = analysis_df.select("defi_diff").sum().item()
        total_hwhype_change = analysis_df.select("hwhype_diff").sum().item()
        total_referral_change = analysis_df.select("referral_diff").sum().item()
        total_overall_change = analysis_df.select("total_diff").sum().item()

        # Wave summary statistics
        total_defi_wave_change = analysis_df.select("defi_wave_diff").sum().item()
        total_referral_wave_change = (
            analysis_df.select("referral_wave_diff").sum().item()
        )
        total_referral_code_wave_change = (
            analysis_df.select("referral_code_wave_diff").sum().item()
        )
        total_community_wave_change = (
            analysis_df.select("community_wave_diff").sum().item()
        )
        total_wave_overall_change = analysis_df.select("total_wave_diff").sum().item()

        print(f"💰 NET CHANGES SUMMARY:")
        print(f"  HWAVE (wei-based):")
        print(f"    • DeFi Allocation:    {int(total_defi_change) / 10**18:+.6f} HWAVE")
        print(
            f"    • HWHYPE Bonus:       {int(total_hwhype_change) / 10**18:+.6f} HWAVE"
        )
        print(
            f"    • Referral Bonus:     {int(total_referral_change) / 10**18:+.6f} HWAVE"
        )
        print(
            f"    • Total Change:       {int(total_overall_change) / 10**18:+.6f} HWAVE"
        )

        print(f"  WAVE (float-based):")
        print(f"    • DeFi Wave:          {float(total_defi_wave_change):+.6f} WAVE")
        print(
            f"    • Referral Bonus:     {float(total_referral_wave_change):+.6f} WAVE"
        )
        print(
            f"    • Referral Code:      {float(total_referral_code_wave_change):+.6f} WAVE"
        )
        print(
            f"    • Community Bonus:    {float(total_community_wave_change):+.6f} WAVE"
        )
        print(f"    • Total Change:       {float(total_wave_overall_change):+.6f} WAVE")

        # Check if changes are only due to precision/rounding
        precision_changes = changed_addresses.filter(
            (pl.col("total_diff").abs() < 1000000000000000)  # Less than 0.001 HWAVE
        ).height

        if precision_changes > 0:
            print(f"\n🔍 PRECISION ANALYSIS:")
            print(f"  • Changes < 0.001 HWAVE: {precision_changes:,} addresses")
            print(
                f"  • Significant changes: {changed_addresses.height - precision_changes:,} addresses"
            )

    # Analyze exact wave column matches
    analyze_exact_wave_matches()


def analyze_exact_wave_matches():
    """Analyze how many addresses have exactly matching wave values."""
    export_dir = project_root / "export"
    current_csv = export_dir / "final_distributed_summary.csv"
    backup_csv = export_dir / "backup" / "final_distributed_summary.csv"

    print(f"\n{'='*60}")
    print("EXACT WAVE COLUMN MATCHES ANALYSIS")
    print(f"{'='*60}")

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
    print(f"Total addresses in both files: {total_common_addresses:,}")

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

        # Count exact matches (handle null values properly)
        exact_matches = merged.filter(
            (pl.col(current_col).is_null() & pl.col(backup_col).is_null())
            | (pl.col(current_col) == pl.col(backup_col))
        ).height

        # Count differences
        differences = total_common_addresses - exact_matches
        match_percentage = (exact_matches / total_common_addresses) * 100

        all_matches[col] = exact_matches

        print(f"  • {description}:")
        print(f"    Exact matches: {exact_matches:,} ({match_percentage:.2f}%)")
        print(f"    Differences:   {differences:,}")

        if differences > 0 and differences <= 10:
            # Show the differing addresses if there are few
            diff_addresses = (
                merged.filter(
                    ~(
                        (pl.col(current_col).is_null() & pl.col(backup_col).is_null())
                        | (pl.col(current_col) == pl.col(backup_col))
                    )
                )
                .select(["wallet_address", current_col, backup_col])
                .to_dicts()
            )

            print(f"    Differing addresses:")
            for addr_data in diff_addresses:
                addr = addr_data["wallet_address"]
                current_val = addr_data[current_col]
                backup_val = addr_data[backup_col]
                print(f"      {addr}: {current_val} vs {backup_val}")
        print()

    # Find addresses that match on ALL wave columns
    all_wave_match_filter = pl.lit(True)
    for col, _ in wave_columns:
        current_col = col
        backup_col = f"{col}_backup"
        all_wave_match_filter = all_wave_match_filter & (
            (pl.col(current_col).is_null() & pl.col(backup_col).is_null())
            | (pl.col(current_col) == pl.col(backup_col))
        )

    all_wave_matches = merged.filter(all_wave_match_filter).height
    all_wave_match_percentage = (all_wave_matches / total_common_addresses) * 100

    print(f"🎯 ADDRESSES WITH ALL WAVE COLUMNS MATCHING:")
    print(
        f"  • Perfect matches: {all_wave_matches:,} ({all_wave_match_percentage:.2f}%)"
    )
    print(f"  • Has differences: {total_common_addresses - all_wave_matches:,}")

    # Show breakdown of partial matches
    print(f"\n📈 PARTIAL MATCH BREAKDOWN:")
    for i in range(len(wave_columns) + 1):
        if i == len(wave_columns):
            count = all_wave_matches
            print(f"  • {i} columns match (all): {count:,} addresses")
        else:
            # This is a complex calculation - let's just show the summary
            partial_count = (
                total_common_addresses - all_wave_matches
                if i == len(wave_columns) - 1
                else 0
            )
            if i == len(wave_columns) - 1:
                print(f"  • Less than all columns match: {partial_count:,} addresses")


if __name__ == "__main__":
    analyze_differences()
