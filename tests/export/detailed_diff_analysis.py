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
            addr_data = current_df.filter(pl.col("wallet_address") == addr).to_dicts()[0]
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
        backup_df.select([
            "wallet_address", "defi_hwave_wei", "hwhype_bonus_hwave_wei", 
            "referral_bonus_hwave_wei", "total_hwave_wei"
        ]),
        on="wallet_address",
        suffix="_backup"
    )

    # Calculate differences
    analysis_df = merged.with_columns([
        (pl.col("defi_hwave_wei").cast(pl.Decimal(38, 0)) - 
         pl.col("defi_hwave_wei_backup").cast(pl.Decimal(38, 0))).alias("defi_diff"),
        (pl.col("hwhype_bonus_hwave_wei").cast(pl.Decimal(38, 0)) - 
         pl.col("hwhype_bonus_hwave_wei_backup").cast(pl.Decimal(38, 0))).alias("hwhype_diff"),
        (pl.col("referral_bonus_hwave_wei").cast(pl.Decimal(38, 0)) - 
         pl.col("referral_bonus_hwave_wei_backup").cast(pl.Decimal(38, 0))).alias("referral_diff"),
        (pl.col("total_hwave_wei").cast(pl.Decimal(38, 0)) - 
         pl.col("total_hwave_wei_backup").cast(pl.Decimal(38, 0))).alias("total_diff")
    ])

    # Find addresses with any changes
    changed_addresses = analysis_df.filter(
        (pl.col("defi_diff") != 0) |
        (pl.col("hwhype_diff") != 0) |
        (pl.col("referral_diff") != 0) |
        (pl.col("total_diff") != 0)
    )

    print(f"  • Addresses with changes: {changed_addresses.height:,}")

    if changed_addresses.height > 0:
        # Show top 10 changes by absolute total difference
        top_changes = changed_addresses.with_columns([
            pl.col("total_diff").abs().alias("abs_total_diff")
        ]).sort("abs_total_diff", descending=True).head(10)

        print(f"\n📈 TOP 10 ALLOCATION CHANGES (by absolute total difference):")
        for i, row in enumerate(top_changes.to_dicts(), 1):
            addr = row["wallet_address"]
            defi_diff = int(row["defi_diff"]) / 10**18
            hwhype_diff = int(row["hwhype_diff"]) / 10**18
            referral_diff = int(row["referral_diff"]) / 10**18
            total_diff = int(row["total_diff"]) / 10**18

            print(f"  {i:2d}. {addr}")
            print(f"      Total:    {total_diff:+15.6f} HWAVE")
            if defi_diff != 0:
                print(f"      DeFi:     {defi_diff:+15.6f} HWAVE")
            if hwhype_diff != 0:
                print(f"      HWHYPE:   {hwhype_diff:+15.6f} HWAVE")
            if referral_diff != 0:
                print(f"      Referral: {referral_diff:+15.6f} HWAVE")
            print()

        # Summary statistics
        total_defi_change = analysis_df.select("defi_diff").sum().item()
        total_hwhype_change = analysis_df.select("hwhype_diff").sum().item()
        total_referral_change = analysis_df.select("referral_diff").sum().item()
        total_overall_change = analysis_df.select("total_diff").sum().item()

        print(f"💰 NET CHANGES SUMMARY:")
        print(f"  • DeFi Allocation:    {int(total_defi_change) / 10**18:+.6f} HWAVE")
        print(f"  • HWHYPE Bonus:       {int(total_hwhype_change) / 10**18:+.6f} HWAVE")
        print(f"  • Referral Bonus:     {int(total_referral_change) / 10**18:+.6f} HWAVE")
        print(f"  • Total Change:       {int(total_overall_change) / 10**18:+.6f} HWAVE")

        # Check if changes are only due to precision/rounding
        precision_changes = changed_addresses.filter(
            (pl.col("total_diff").abs() < 1000000000000000)  # Less than 0.001 HWAVE
        ).height

        if precision_changes > 0:
            print(f"\n🔍 PRECISION ANALYSIS:")
            print(f"  • Changes < 0.001 HWAVE: {precision_changes:,} addresses")
            print(f"  • Significant changes: {changed_addresses.height - precision_changes:,} addresses")


if __name__ == "__main__":
    analyze_differences()