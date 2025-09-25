#!/usr/bin/env python3
"""
Comprehensive CSV Comparison Analysis

Provides complete analysis of differences between current and backup CSV files,
including allocation changes, address differences, and wave column precision matching.
All results are logged to files for detailed review.

Usage: python tests/comprehensive_csv_comparison.py
"""

import sys
import os
import shutil
from pathlib import Path
from datetime import datetime
from decimal import Decimal
import polars as pl

# Add the project root to the path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Configuration
OUTPUT_DIR = "logs/comprehensive_comparison"
DECIMAL_PRECISION = 6  # Following config.py


def setup_output_dir():
    """Setup and clean the output directory for comparison logs."""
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


def analyze_comprehensive_differences():
    """Complete analysis of CSV differences with logging."""
    # Setup logging
    setup_output_dir()

    export_dir = project_root / "export"
    current_csv = export_dir / "final_distributed_summary.csv"
    backup_csv = export_dir / "backup" / "final_distributed_summary.csv"

    analysis_header = f"""COMPREHENSIVE CSV COMPARISON ANALYSIS
{'=' * 60}
Current CSV: {current_csv}
Backup CSV:  {backup_csv}
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

This analysis covers:
1. Address Set Changes (new/removed addresses)
2. HWAVE Allocation Changes (wei-based token amounts)
3. Wave Column Precision Matching (exact string comparison)
4. Summary Statistics and Rankings

"""

    print(analysis_header)
    log_to_file("analysis_header.txt", analysis_header)

    # Load both files
    current_df = pl.read_csv(current_csv, infer_schema_length=0)
    backup_df = pl.read_csv(backup_csv, infer_schema_length=0)

    file_info = f"""FILE INFORMATION
{'=' * 30}
Current CSV: {current_df.height:,} rows, {current_df.width} columns
Backup CSV:  {backup_df.height:,} rows, {backup_df.width} columns

"""
    print(file_info)
    log_to_file("file_info.txt", file_info)

    # 1. ADDRESS SET ANALYSIS
    analyze_address_changes(current_df, backup_df)

    # 2. ALLOCATION CHANGES ANALYSIS
    analyze_allocation_changes(current_df, backup_df)

    # 3. WAVE COLUMN PRECISION ANALYSIS
    analyze_wave_precision(current_df, backup_df)

    # 4. CREATE COMPREHENSIVE SUMMARY
    create_comprehensive_summary()


def analyze_address_changes(current_df, backup_df):
    """Analyze address set changes between files."""
    section_header = f"\n{'=' * 60}\n1. ADDRESS SET CHANGES ANALYSIS\n{'=' * 60}\n"
    print(section_header)

    # Find addresses only in each file
    current_addresses = set(current_df.select("wallet_address").to_series().to_list())
    backup_addresses = set(backup_df.select("wallet_address").to_series().to_list())

    only_in_current = current_addresses - backup_addresses
    only_in_backup = backup_addresses - current_addresses
    common_addresses = current_addresses & backup_addresses

    address_summary = f"""ADDRESS SET SUMMARY
{'=' * 30}
New addresses (current only):    {len(only_in_current):,}
Removed addresses (backup only): {len(only_in_backup):,}
Common addresses:                {len(common_addresses):,}
Total unique addresses:          {len(current_addresses | backup_addresses):,}

"""
    print(address_summary)
    log_to_file("address_summary.txt", address_summary)

    # Log new addresses if any
    if only_in_current:
        new_addresses_content = (
            f"NEW ADDRESSES ({len(only_in_current)} addresses)\n{'=' * 50}\n\n"
        )
        new_summary = "🆕 NEW ADDRESSES:\n"
        for addr in only_in_current:
            addr_data = current_df.filter(pl.col("wallet_address") == addr).to_dicts()[
                0
            ]
            total_hwave = Decimal(addr_data["total_hwave_wei"]) / Decimal(10**18)
            line = f"  • {addr}: {total_hwave:.6f} HWAVE total\n"
            new_summary += line
            new_addresses_content += f"Wallet: {addr}\n  Total HWAVE: {total_hwave:.6f}\n  Total Wei: {addr_data['total_hwave_wei']}\n\n"

        print(new_summary)
        log_to_file("new_addresses.txt", new_addresses_content)

    # Log removed addresses if any
    if only_in_backup:
        removed_addresses_content = (
            f"REMOVED ADDRESSES ({len(only_in_backup)} addresses)\n{'=' * 50}\n\n"
        )
        removed_summary = "🗑️  REMOVED ADDRESSES:\n"
        for addr in only_in_backup:
            addr_data = backup_df.filter(pl.col("wallet_address") == addr).to_dicts()[0]
            total_hwave = Decimal(addr_data["total_hwave_wei"]) / Decimal(10**18)
            line = f"  • {addr}: {total_hwave:.6f} HWAVE total\n"
            removed_summary += line
            removed_addresses_content += f"Wallet: {addr}\n  Total HWAVE: {total_hwave:.6f}\n  Total Wei: {addr_data['total_hwave_wei']}\n\n"

        print(removed_summary)
        log_to_file("removed_addresses.txt", removed_addresses_content)


def analyze_allocation_changes(current_df, backup_df):
    """Analyze HWAVE allocation changes in common addresses."""
    section_header = f"\n{'=' * 60}\n2. HWAVE ALLOCATION CHANGES ANALYSIS\n{'=' * 60}\n"
    print(section_header)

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
        ]
    )

    # Find addresses with any changes
    changed_addresses = analysis_df.filter(
        (pl.col("defi_diff") != 0)
        | (pl.col("hwhype_diff") != 0)
        | (pl.col("referral_diff") != 0)
        | (pl.col("total_diff") != 0)
    )

    allocation_summary = f"""ALLOCATION CHANGES SUMMARY
{'=' * 30}
Common addresses analyzed:       {merged.height:,}
Addresses with changes:          {changed_addresses.height:,}
Addresses unchanged:             {merged.height - changed_addresses.height:,}
Change rate:                     {(changed_addresses.height / merged.height) * 100:.2f}%

"""
    print(allocation_summary)
    log_to_file("allocation_summary.txt", allocation_summary)

    if changed_addresses.height > 0:
        # Show top 10 changes by absolute total difference
        top_changes = (
            changed_addresses.with_columns(
                [pl.col("total_diff").abs().alias("abs_total_diff")]
            )
            .sort("abs_total_diff", descending=True)
            .head(10)
        )

        top_changes_content = f"TOP 10 ALLOCATION CHANGES\n{'=' * 40}\n\n"
        top_changes_summary = (
            "📈 TOP 10 ALLOCATION CHANGES (by absolute total difference):\n"
        )

        for i, row in enumerate(top_changes.to_dicts(), 1):
            addr = row["wallet_address"]
            defi_diff = Decimal(str(row["defi_diff"])) / Decimal(10**18)
            hwhype_diff = Decimal(str(row["hwhype_diff"])) / Decimal(10**18)
            referral_diff = Decimal(str(row["referral_diff"])) / Decimal(10**18)
            total_diff = Decimal(str(row["total_diff"])) / Decimal(10**18)

            change_detail = (
                f"  {i:2d}. {addr}\n      HWAVE Total:     {total_diff:+15.6f} HWAVE\n"
            )
            top_changes_content += (
                f"#{i} - {addr}\n  HWAVE Total Change: {total_diff:+15.6f} HWAVE\n"
            )

            if defi_diff != 0:
                change_detail += f"      HWAVE DeFi:     {defi_diff:+15.6f} HWAVE\n"
                top_changes_content += (
                    f"  HWAVE DeFi Change: {defi_diff:+15.6f} HWAVE\n"
                )
            if hwhype_diff != 0:
                change_detail += f"      HWAVE HWHYPE:   {hwhype_diff:+15.6f} HWAVE\n"
                top_changes_content += (
                    f"  HWAVE HWHYPE Change: {hwhype_diff:+15.6f} HWAVE\n"
                )
            if referral_diff != 0:
                change_detail += f"      HWAVE Referral: {referral_diff:+15.6f} HWAVE\n"
                top_changes_content += (
                    f"  HWAVE Referral Change: {referral_diff:+15.6f} HWAVE\n"
                )

            change_detail += "\n"
            top_changes_content += "\n"
            top_changes_summary += change_detail

        print(top_changes_summary)
        log_to_file("top_10_changes.txt", top_changes_content)

        # Summary statistics
        total_defi_change = analysis_df.select("defi_diff").sum().item()
        total_hwhype_change = analysis_df.select("hwhype_diff").sum().item()
        total_referral_change = analysis_df.select("referral_diff").sum().item()
        total_overall_change = analysis_df.select("total_diff").sum().item()

        net_changes_content = f"NET CHANGES SUMMARY\n{'=' * 30}\n\n"
        net_changes_summary = "💰 NET CHANGES SUMMARY:\n"
        net_changes_summary += f"  HWAVE (wei-based):\n"
        net_changes_summary += f"    • DeFi Allocation:    {Decimal(str(total_defi_change)) / Decimal(10**18):+.6f} HWAVE\n"
        net_changes_summary += f"    • HWHYPE Bonus:       {Decimal(str(total_hwhype_change)) / Decimal(10**18):+.6f} HWAVE\n"
        net_changes_summary += f"    • Referral Bonus:     {Decimal(str(total_referral_change)) / Decimal(10**18):+.6f} HWAVE\n"
        net_changes_summary += f"    • Total Change:       {Decimal(str(total_overall_change)) / Decimal(10**18):+.6f} HWAVE\n"

        net_changes_content += f"DeFi Allocation Change:    {Decimal(str(total_defi_change)) / Decimal(10**18):+.6f} HWAVE\n"
        net_changes_content += f"HWHYPE Bonus Change:       {Decimal(str(total_hwhype_change)) / Decimal(10**18):+.6f} HWAVE\n"
        net_changes_content += f"Referral Bonus Change:     {Decimal(str(total_referral_change)) / Decimal(10**18):+.6f} HWAVE\n"
        net_changes_content += f"Total Net Change:          {Decimal(str(total_overall_change)) / Decimal(10**18):+.6f} HWAVE\n\n"
        net_changes_content += f"Raw Wei Values:\n"
        net_changes_content += f"DeFi Change Wei:    {str(total_defi_change)}\n"
        net_changes_content += f"HWHYPE Change Wei:  {str(total_hwhype_change)}\n"
        net_changes_content += f"Referral Change Wei: {str(total_referral_change)}\n"
        net_changes_content += f"Total Change Wei:   {str(total_overall_change)}\n"

        print(net_changes_summary)
        log_to_file("net_changes.txt", net_changes_content)

        # Check if changes are only due to precision/rounding
        precision_changes = changed_addresses.filter(
            pl.col("total_diff").abs() < 1000000000000000  # Less than 0.001 HWAVE
        ).height

        if precision_changes > 0:
            precision_summary = f"\n🔍 PRECISION ANALYSIS:\n"
            precision_summary += (
                f"  • Changes < 0.001 HWAVE: {precision_changes:,} addresses\n"
            )
            precision_summary += f"  • Significant changes: {changed_addresses.height - precision_changes:,} addresses\n"

            precision_content = f"PRECISION ANALYSIS\n{'=' * 30}\n\n"
            precision_content += (
                f"Small changes (< 0.001 HWAVE): {precision_changes:,} addresses\n"
            )
            precision_content += f"Significant changes (≥ 0.001 HWAVE): {changed_addresses.height - precision_changes:,} addresses\n"
            precision_content += (
                f"Total addresses with changes: {changed_addresses.height:,}\n"
            )

            print(precision_summary)
            log_to_file("precision_analysis.txt", precision_content)


def analyze_wave_precision(current_df, backup_df):
    """Analyze wave column precision matching."""
    section_header = f"\n{'=' * 60}\n3. WAVE COLUMN PRECISION ANALYSIS\n{'=' * 60}\n"
    print(section_header)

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
    wave_precision_summary = (
        f"Total addresses in both files: {total_common_addresses:,}\n"
    )
    print(wave_precision_summary)

    wave_columns = [
        ("defi_wave", "DeFi Wave"),
        ("referral_bonus_wave", "Referral Bonus Wave"),
        ("referral_code_bonus_wave", "Referral Code Bonus Wave"),
        ("community_bonus_wave", "Community Bonus Wave"),
        ("total_wave", "Total Wave"),
    ]

    column_results = f"WAVE COLUMN PRECISION MATCHING\n{'=' * 40}\n\n"
    column_results += f"Total addresses analyzed: {total_common_addresses:,}\n\n"
    column_results += f"📊 EXACT MATCHES BY COLUMN:\n"

    console_output = f"📊 EXACT MATCHES BY COLUMN:\n"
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

        column_detail = f"  • {description}:\n    ✅ Exact matches: {exact_matches:,} ({match_percentage:.2f}%)\n    ❌ Differences:   {differences:,}\n"
        console_output += column_detail
        column_results += f"\n{description}:\n  Exact matches: {exact_matches:,} ({match_percentage:.2f}%)\n  Differences: {differences:,}\n"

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

            diff_detail = f"    🔍 Differing addresses:\n"
            diff_file_content = f"DIFFERENCES IN {description.upper()}\n{'=' * 50}\n\nTotal differences: {differences:,}\n\n"

            for i, addr_data in enumerate(diff_addresses):
                if i >= 10:  # Limit to first 10 in console
                    diff_detail += f"       ... and {len(diff_addresses) - 10} more\n"
                    break
                addr = addr_data["wallet_address"]
                current_val = addr_data[current_col]
                backup_val = addr_data[backup_col]
                current_decimal = Decimal(str(current_val or 0))
                backup_decimal = Decimal(str(backup_val or 0))
                diff = current_decimal - backup_decimal
                diff_detail += f"       {addr[:10]}... Current: {current_val}, Backup: {backup_val} (diff: {diff:+.10f})\n"

            # Log all differences to file
            for addr_data in diff_addresses:
                addr = addr_data["wallet_address"]
                current_val = addr_data[current_col]
                backup_val = addr_data[backup_col]
                current_decimal = Decimal(str(current_val or 0))
                backup_decimal = Decimal(str(backup_val or 0))
                diff = current_decimal - backup_decimal
                diff_file_content += f"Wallet: {addr}\n  Current: {current_val}\n  Backup:  {backup_val}\n  Diff:    {diff:+.10f}\n\n"

            console_output += diff_detail
            column_results += f"  Sample differences: {min(10, len(diff_addresses))} of {len(diff_addresses)} shown above\n"

            # Log individual column differences to separate files
            if differences > 0:
                diff_filename = f"wave_differences_{col.replace('_', '-')}.txt"
                log_to_file(diff_filename, diff_file_content)

        console_output += "\n"

    print(console_output)
    log_to_file("wave_column_analysis.txt", column_results)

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

    summary_section = f"🎯 SUMMARY - ADDRESSES WITH ALL WAVE COLUMNS MATCHING:\n  ✅ Perfect matches (all 5 columns): {all_wave_matches:,} ({all_wave_match_percentage:.2f}%)\n  ❌ Has any differences:             {total_common_addresses - all_wave_matches:,}\n"
    print(summary_section)

    wave_summary_content = f"WAVE COLUMN MATCHING SUMMARY\n{'=' * 40}\n\n"
    wave_summary_content += f"Total addresses: {total_common_addresses:,}\n"
    wave_summary_content += f"Perfect matches (all 5 columns): {all_wave_matches:,} ({all_wave_match_percentage:.2f}%)\n"
    wave_summary_content += (
        f"Addresses with differences: {total_common_addresses - all_wave_matches:,}\n\n"
    )

    # Calculate how many columns match for addresses that don't have perfect matches
    if total_common_addresses - all_wave_matches > 0:
        breakdown_section = f"\n📊 BREAKDOWN OF NON-PERFECT MATCHES:\n"
        print(breakdown_section)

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

        breakdown_content = "NON-PERFECT MATCHES BREAKDOWN\n{'=' * 40}\n\n"
        for num_matches in range(4, -1, -1):  # 4, 3, 2, 1, 0
            count_with_n_matches = match_counts.filter(
                pl.col("match_count") == num_matches
            ).height

            if count_with_n_matches > 0:
                match_detail = f"  • {num_matches} columns match: {count_with_n_matches:,} addresses\n"
                breakdown_section += match_detail
                breakdown_content += (
                    f"{num_matches} columns match: {count_with_n_matches:,} addresses\n"
                )
                print(match_detail)

        wave_summary_content += f"\n{breakdown_content}"

        # Log detailed information about non-perfect matches
        non_perfect_details = f"DETAILED NON-PERFECT MATCHES\n{'=' * 50}\n\nTotal non-perfect matches: {non_perfect.height:,}\n\n"

        for row in non_perfect.to_dicts():
            non_perfect_details += f"Wallet: {row['wallet_address']}\n"
            for col, desc in wave_columns:
                current_val = row[col]
                backup_val = row[f"{col}_backup"]
                if str(current_val) != str(backup_val):
                    current_decimal = Decimal(str(current_val or 0))
                    backup_decimal = Decimal(str(backup_val or 0))
                    diff = current_decimal - backup_decimal
                    non_perfect_details += f"  {desc}: {current_val} vs {backup_val} (diff: {diff:+.10f})\n"
            non_perfect_details += "\n"

        log_to_file("non_perfect_wave_matches.txt", non_perfect_details)

    log_to_file("wave_summary.txt", wave_summary_content)

    final_result = f"\n🏆 FINAL WAVE PRECISION RESULT:\n  Addresses with EXACT wave column matches: {all_wave_matches:,} out of {total_common_addresses:,}\n  Match rate: {all_wave_match_percentage:.2f}%\n"
    print(final_result)


def create_comprehensive_summary():
    """Create a comprehensive summary of all analyses."""
    summary_content = f"""COMPREHENSIVE CSV COMPARISON - FINAL SUMMARY
{'=' * 60}
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

ANALYSIS OVERVIEW:
This comprehensive comparison analyzed differences between current and backup
CSV files across three main dimensions:

1. ADDRESS SET CHANGES
   - New addresses added to current file
   - Addresses removed from backup file
   - Common addresses between files

2. HWAVE ALLOCATION CHANGES  
   - Wei-based token allocation differences
   - Top changes by magnitude
   - Net changes across all allocation types
   - Precision vs significant change analysis

3. WAVE COLUMN PRECISION MATCHING
   - Exact string-based comparison of wave columns
   - Individual column difference analysis
   - Perfect vs partial match breakdown

DETAILED LOGS:
All detailed results have been saved to individual log files in:
{OUTPUT_DIR}/

KEY FILES:
- address_summary.txt - Address set change overview
- allocation_summary.txt - HWAVE allocation change summary  
- top_10_changes.txt - Largest allocation changes
- net_changes.txt - Total net changes across all allocations
- wave_column_analysis.txt - Wave precision matching details
- wave_differences_*.txt - Individual wave column differences
- non_perfect_wave_matches.txt - Detailed partial match analysis

ANALYSIS COMPLETE ✅
"""

    log_to_file("comprehensive_summary.txt", summary_content)
    print(f"\n✅ Comprehensive analysis complete! All logs saved to: {OUTPUT_DIR}")


if __name__ == "__main__":
    print("COMPREHENSIVE CSV COMPARISON ANALYSIS")
    print("=" * 60)
    analyze_comprehensive_differences()
