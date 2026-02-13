#!/usr/bin/env python3
"""
All Wave Differences Analysis

Detailed analysis of all addresses that had wave column differences
between current and backup CSV files, including their protocol participation.

Usage: python tests/export/all_wave_diffs_analysis.py
"""

import sys
from pathlib import Path

import polars as pl

# Add the project root to the path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))


def analyze_all_wave_differences():
    """Analyze all addresses with wave differences in detail."""
    export_dir = project_root / "export"
    current_csv = export_dir / "final_distributed_summary.csv"
    backup_csv = export_dir / "backup" / "final_distributed_summary.csv"
    hwhlp_csv = (
        project_root / "cache" / "data" / "1_hwhlp_999__account_latest_endpoint.csv"
    )

    print("ALL WAVE DIFFERENCES DETAILED ANALYSIS")
    print("=" * 60)

    # Load the CSV files
    current_df = pl.read_csv(current_csv, infer_schema_length=0)
    backup_df = pl.read_csv(backup_csv, infer_schema_length=0)
    hwhlp_df = pl.read_csv(hwhlp_csv, infer_schema_length=0)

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
                "defi_hwave_wei",
                "hwhype_bonus_hwave_wei",
                "referral_bonus_hwave_wei",
                "total_hwave_wei",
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
    )

    print(f"Found {addresses_with_wave_diffs.height} addresses with wave differences")
    print(f"\n{'=' * 80}")
    print("DETAILED ANALYSIS OF ALL ADDRESSES WITH WAVE DIFFERENCES")
    print(f"{'=' * 80}")

    # Analyze each address
    for i, row in enumerate(addresses_with_wave_diffs.to_dicts(), 1):
        addr = row["wallet_address"]
        print(f"\n{i:2d}. ADDRESS: {addr}")
        print(f"    {'=' * 50}")

        # Show wave differences
        # wave_changes = []
        columns_to_check = [
            ("defi_wave", "DeFi"),
            ("referral_bonus_wave", "Referral Bonus"),
            ("referral_code_bonus_wave", "Referral Code"),
            ("community_bonus_wave", "Community"),
            ("total_wave", "Total"),
        ]

        print("    📊 WAVE CHANGES:")
        has_changes = False
        for col, name in columns_to_check:
            current_val = row[col]
            backup_val = row[f"{col}_backup"]
            if str(current_val) != str(backup_val):
                diff = float(current_val or 0) - float(backup_val or 0)
                print(
                    f"      • {name:15}: {backup_val:>15} → {current_val:>15} (diff: {diff:+.6f})"
                )
                has_changes = True

        if not has_changes:
            print("      • No changes detected (string comparison issue)")

        # Get HWHLP protocol data for this address
        hwhlp_data = hwhlp_df.filter(pl.col("wallet_address") == addr)

        if hwhlp_data.height > 0:
            print("\n    🔬 PROTOCOL PARTICIPATION:")

            # Group by sub_protocol_id and show details
            protocols = hwhlp_data.to_dicts()
            protocol_summary = {}

            for protocol_entry in protocols:
                sub_protocol = protocol_entry.get("sub_protocol_id", "Unknown")
                points_str = protocol_entry.get("points", "")
                balance = protocol_entry.get("latest_balance", "0")

                if sub_protocol not in protocol_summary:
                    protocol_summary[sub_protocol] = {
                        "points": points_str,
                        "balance": balance,
                        "count": 1,
                    }
                else:
                    protocol_summary[sub_protocol]["count"] += 1

            for protocol, data in protocol_summary.items():
                count_str = f" (×{data['count']})" if data["count"] > 1 else ""
                print(
                    f"      • {protocol:15}{count_str}: balance={data['balance']}, points={data['points']}"
                )

                # For earn protocol, try to extract specific point values
                if protocol == "earn" and data["points"]:
                    try:
                        import json

                        points_data = json.loads(data["points"])
                        print("        Earn points breakdown:")
                        for point_entry in points_data:
                            point_id = point_entry.get("point_id", "unknown")
                            points_val = point_entry.get("points", "0")
                            print(f"          - {point_id}: {points_val}")
                    except Exception as e:
                        print(f"Error parsing earn points: {e}")
                        print(f"        Raw points: {data['points']}")
        else:
            print("\n    ❌ NOT FOUND in HWHLP data")

        # Show HWAVE allocation changes
        print("\n    💰 HWAVE ALLOCATION CHANGES:")
        hwave_columns = [
            ("defi_hwave_wei", "DeFi HWAVE"),
            ("hwhype_bonus_hwave_wei", "HWHYPE Bonus"),
            ("referral_bonus_hwave_wei", "Referral Bonus"),
            ("total_hwave_wei", "Total HWAVE"),
        ]

        for col, name in hwave_columns:
            current_val = int(row[col])
            backup_val = int(row[f"{col}_backup"])
            if current_val != backup_val:
                diff_wei = current_val - backup_val
                diff_hwave = diff_wei / 10**18
                print(f"      • {name:15}: {diff_hwave:+.6f} HWAVE ({diff_wei:+,} wei)")

    # Summary statistics
    print(f"\n{'=' * 80}")
    print("SUMMARY STATISTICS")
    print(f"{'=' * 80}")

    # Count by type of change
    defi_changes = addresses_with_wave_diffs.filter(
        pl.col("defi_wave").cast(pl.Utf8) != pl.col("defi_wave_backup").cast(pl.Utf8)
    ).height

    community_changes = addresses_with_wave_diffs.filter(
        pl.col("community_bonus_wave").cast(pl.Utf8)
        != pl.col("community_bonus_wave_backup").cast(pl.Utf8)
    ).height

    total_changes = addresses_with_wave_diffs.filter(
        pl.col("total_wave").cast(pl.Utf8) != pl.col("total_wave_backup").cast(pl.Utf8)
    ).height

    print("Addresses with changes by column:")
    print(f"  • DeFi Wave changes:      {defi_changes}")
    print(f"  • Community Wave changes: {community_changes}")
    print(f"  • Total Wave changes:     {total_changes}")

    # Protocol distribution for all wave diff addresses
    all_wave_diff_addresses = [
        row["wallet_address"] for row in addresses_with_wave_diffs.to_dicts()
    ]

    wave_diff_hwhlp_data = hwhlp_df.filter(
        pl.col("wallet_address").is_in(all_wave_diff_addresses)
    )

    if wave_diff_hwhlp_data.height > 0:
        print("\nProtocol participation summary for wave diff addresses:")
        protocol_counts = {}

        for entry in wave_diff_hwhlp_data.to_dicts():
            protocol = entry.get("sub_protocol_id", "Unknown")
            if protocol in protocol_counts:
                protocol_counts[protocol] += 1
            else:
                protocol_counts[protocol] = 1

        # Sort by count
        sorted_protocols = sorted(
            protocol_counts.items(), key=lambda x: x[1], reverse=True
        )

        for protocol, count in sorted_protocols:
            print(f"  • {protocol:15}: {count} entries")


if __name__ == "__main__":
    analyze_all_wave_differences()
