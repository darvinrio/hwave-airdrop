#!/usr/bin/env python3
"""
Wave Differences vs Earn Protocol Overlap Analysis

Checks for overlap between addresses that had wave column differences
in the CSV comparison and addresses with sub_protocol_id = 'earn' in
the hwhlp account data.

Usage: python tests/export/wave_diff_earn_overlap.py
"""

import sys
from pathlib import Path
import polars as pl

# Add the project root to the path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))


def analyze_overlap():
    """Analyze overlap between wave differences and earn protocol addresses."""
    export_dir = project_root / "export"
    current_csv = export_dir / "final_distributed_summary.csv"
    backup_csv = export_dir / "backup" / "final_distributed_summary.csv"
    hwhlp_csv = (
        project_root / "cache" / "data" / "1_hwhlp_999__account_latest_endpoint.csv"
    )

    print("WAVE DIFFERENCES vs EARN PROTOCOL OVERLAP ANALYSIS")
    print("=" * 60)
    print(f"Current CSV: {current_csv}")
    print(f"Backup CSV:  {backup_csv}")
    print(f"HWHLP CSV:   {hwhlp_csv}")

    # Load the CSV files
    current_df = pl.read_csv(current_csv, infer_schema_length=0)
    backup_df = pl.read_csv(backup_csv, infer_schema_length=0)
    hwhlp_df = pl.read_csv(hwhlp_csv, infer_schema_length=0)

    print(f"\nData loaded:")
    print(f"  Current CSV: {current_df.height:,} rows")
    print(f"  Backup CSV:  {backup_df.height:,} rows")
    print(f"  HWHLP CSV:   {hwhlp_df.height:,} rows")

    # Join current and backup to find addresses with wave differences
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

    # Find addresses with ANY wave column differences (exact string comparison)
    addresses_with_wave_diffs = merged.filter(
        (pl.col("defi_wave").cast(pl.Utf8) != pl.col("defi_wave_backup").cast(pl.Utf8))
        | (
            pl.col("referral_bonus_wave").cast(pl.Utf8)
            != pl.col("referral_bonus_wave_backup").cast(pl.Utf8)
        )
        | (
            pl.col("referral_code_bonus_wave").cast(pl.Utf8)
            != pl.col("referral_code_bonus_wave_backup").cast(pl.Utf8)
        )
        | (
            pl.col("community_bonus_wave").cast(pl.Utf8)
            != pl.col("community_bonus_wave_backup").cast(pl.Utf8)
        )
        | (
            pl.col("total_wave").cast(pl.Utf8)
            != pl.col("total_wave_backup").cast(pl.Utf8)
        )
    ).select("wallet_address")

    wave_diff_addresses = set(addresses_with_wave_diffs.to_series().to_list())

    print(f"\n📊 WAVE DIFFERENCES ANALYSIS:")
    print(f"  Addresses with wave differences: {len(wave_diff_addresses):,}")

    # Check sub_protocol_id values in hwhlp data
    sub_protocol_counts = (
        hwhlp_df.group_by("sub_protocol_id")
        .agg(pl.count())
        .sort("count", descending=True)
    )
    print(f"\n📊 SUB_PROTOCOL_ID DISTRIBUTION:")
    for row in sub_protocol_counts.to_dicts():
        print(f"  {row['sub_protocol_id']}: {row['count']:,} addresses")

    # Find addresses with sub_protocol_id = 'earn'
    earn_addresses_df = hwhlp_df.filter(pl.col("sub_protocol_id") == "earn")
    earn_addresses = set(
        earn_addresses_df.select("wallet_address").to_series().to_list()
    )

    print(f"\n📊 EARN PROTOCOL ANALYSIS:")
    print(f"  Addresses with sub_protocol_id = 'earn': {len(earn_addresses):,}")

    # Find overlap
    overlap_addresses = wave_diff_addresses & earn_addresses

    print(f"\n🎯 OVERLAP ANALYSIS:")
    print(f"  Wave differences addresses: {len(wave_diff_addresses):,}")
    print(f"  Earn protocol addresses:    {len(earn_addresses):,}")
    print(f"  Overlap:                    {len(overlap_addresses):,}")

    if len(earn_addresses) > 0:
        overlap_percentage = (len(overlap_addresses) / len(earn_addresses)) * 100
        print(f"  Overlap rate (earn):        {overlap_percentage:.2f}%")

    if len(wave_diff_addresses) > 0:
        overlap_percentage_wave = (
            len(overlap_addresses) / len(wave_diff_addresses)
        ) * 100
        print(f"  Overlap rate (wave diffs):  {overlap_percentage_wave:.2f}%")

    # Show overlapping addresses
    if overlap_addresses:
        print(f"\n🔍 OVERLAPPING ADDRESSES:")
        overlap_list = list(overlap_addresses)
        for i, addr in enumerate(overlap_list):
            if i >= 10:  # Limit to first 10
                print(f"  ... and {len(overlap_list) - 10} more")
                break
            print(f"  {addr}")

        # Get detailed info for overlapping addresses
        if len(overlap_list) <= 10:
            print(f"\n📋 DETAILED INFO FOR OVERLAPPING ADDRESSES:")
            for addr in overlap_list:
                # Get wave differences
                addr_wave_data = merged.filter(
                    pl.col("wallet_address") == addr
                ).to_dicts()[0]

                # Get earn protocol data
                addr_earn_data = earn_addresses_df.filter(
                    pl.col("wallet_address") == addr
                ).to_dicts()[0]

                print(f"\n  Address: {addr}")

                # Show wave differences
                wave_changes = []
                columns_to_check = [
                    ("defi_wave", "DeFi"),
                    ("referral_bonus_wave", "Referral Bonus"),
                    ("referral_code_bonus_wave", "Referral Code"),
                    ("community_bonus_wave", "Community"),
                    ("total_wave", "Total"),
                ]

                for col, name in columns_to_check:
                    current_val = addr_wave_data[col]
                    backup_val = addr_wave_data[f"{col}_backup"]
                    if str(current_val) != str(backup_val):
                        diff = float(current_val or 0) - float(backup_val or 0)
                        wave_changes.append(f"{name}: {diff:+.6f} WAVE")

                if wave_changes:
                    print(f"    Wave changes: {', '.join(wave_changes)}")

                # Show earn protocol info
                points_str = addr_earn_data.get("points", "")
                print(f"    Earn protocol points: {points_str}")

                balance_str = addr_earn_data.get("latest_balance", "")
                print(f"    Latest balance: {balance_str}")
    else:
        print(f"\n✅ NO OVERLAP FOUND")
        print(
            f"  None of the {len(wave_diff_addresses)} addresses with wave differences"
        )
        print(f"  have sub_protocol_id = 'earn' in the HWHLP data.")

    # Additional analysis: Check if wave diff addresses appear in hwhlp data at all
    hwhlp_all_addresses = set(hwhlp_df.select("wallet_address").to_series().to_list())
    wave_diff_in_hwhlp = wave_diff_addresses & hwhlp_all_addresses

    print(f"\n📊 ADDITIONAL ANALYSIS:")
    print(f"  Wave diff addresses in HWHLP data: {len(wave_diff_in_hwhlp):,}")

    if len(wave_diff_in_hwhlp) > 0:
        # Show sub_protocol_id distribution for wave diff addresses
        wave_diff_hwhlp_data = hwhlp_df.filter(
            pl.col("wallet_address").is_in(list(wave_diff_in_hwhlp))
        )

        sub_protocol_dist = (
            wave_diff_hwhlp_data.group_by("sub_protocol_id")
            .agg(pl.count())
            .sort("count", descending=True)
        )

        print(f"  Sub-protocol distribution for wave diff addresses:")
        for row in sub_protocol_dist.to_dicts():
            print(f"    {row['sub_protocol_id']}: {row['count']:,} addresses")


if __name__ == "__main__":
    analyze_overlap()
