#!/usr/bin/env python3
"""
CSV Comparison Test Suite

Compares current CSV (export/final_distributed_summary.csv) with
backup CSV (export/backup/final_distributed_summary.csv) to identify
differences in allocations and data integrity.

This test suite uses dual implementations for numerical operations:
1. Polars with pl.Decimal(38,0) for large integers and pl.Decimal(None, 6) for floating point
2. Python native int and float operations

This ensures consistency and accuracy in difference calculations.
"""

import os
import sys
from pathlib import Path

import polars as pl

# Add the project root to the path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))


class CSVComparisonTests:
    """Test suite for comparing current vs backup CSV files."""

    def __init__(self):
        self.export_dir = project_root / "export"
        self.current_csv = self.export_dir / "final_distributed_summary.csv"
        self.backup_csv = self.export_dir / "backup" / "final_distributed_summary.csv"
        self.errors = []
        self.passed_tests = []
        self.warnings = []

    def log_error(self, test_name: str, message: str):
        """Log an error with test name and message."""
        self.errors.append(f"❌ {test_name}: {message}")

    def log_pass(self, test_name: str):
        """Log a passed test."""
        self.passed_tests.append(f"✅ {test_name}")

    def log_warning(self, test_name: str, message: str):
        """Log a warning with test name and message."""
        self.warnings.append(f"⚠️  {test_name}: {message}")

    def run_all_tests(self):
        """Run all comparison tests and report results."""
        print("Running CSV comparison tests...")
        print(f"Current CSV: {self.current_csv}")
        print(f"Backup CSV:  {self.backup_csv}")

        # Check if files exist
        if not self.current_csv.exists():
            self.log_error("File Check", f"Current CSV not found: {self.current_csv}")
            return

        if not self.backup_csv.exists():
            self.log_error("File Check", f"Backup CSV not found: {self.backup_csv}")
            return

        # Run comparison tests
        self.test_file_structure()
        self.test_row_count_differences()
        self.test_wallet_address_differences()
        self.test_allocation_differences()
        self.test_wave_column_differences()
        self.test_sybil_differences()
        self.test_hwhype_eligibility_differences()
        self.test_summary_statistics()

        # Report results
        print(f"\n{'='*60}")
        print("COMPARISON RESULTS")
        print(f"{'='*60}")

        if self.passed_tests:
            print(f"\n✅ {len(self.passed_tests)} test(s) passed:")
            for test in self.passed_tests:
                print(f"  {test}")

        if self.warnings:
            print(f"\n⚠️  {len(self.warnings)} warning(s):")
            for warning in self.warnings:
                print(f"  {warning}")

        if self.errors:
            print(f"\n❌ {len(self.errors)} error(s):")
            for error in self.errors:
                print(f"  {error}")
            return False

        return True

    def test_file_structure(self):
        """Test that both files have the same column structure."""
        try:
            current_df = pl.read_csv(self.current_csv, infer_schema_length=0)
            backup_df = pl.read_csv(self.backup_csv, infer_schema_length=0)

            current_cols = set(current_df.columns)
            backup_cols = set(backup_df.columns)

            missing_in_current = backup_cols - current_cols
            missing_in_backup = current_cols - backup_cols

            if missing_in_current or missing_in_backup:
                issues = []
                if missing_in_current:
                    issues.append(f"Missing in current: {missing_in_current}")
                if missing_in_backup:
                    issues.append(f"Missing in backup: {missing_in_backup}")
                self.log_error("Column Structure", "; ".join(issues))
            else:
                self.log_pass(f"Column Structure - {len(current_cols)} columns match")

        except Exception as e:
            self.log_error("File Structure", f"Failed to compare structure: {e}")

    def test_row_count_differences(self):
        """Test row count differences between files."""
        try:
            current_df = pl.read_csv(self.current_csv, infer_schema_length=0)
            backup_df = pl.read_csv(self.backup_csv, infer_schema_length=0)

            current_count = current_df.height
            backup_count = backup_df.height
            diff = current_count - backup_count

            if diff == 0:
                self.log_pass(f"Row Count - {current_count:,} rows (no change)")
            elif diff > 0:
                self.log_warning(
                    "Row Count",
                    f"Current has {diff:,} more rows ({current_count:,} vs {backup_count:,})",
                )
            else:
                self.log_warning(
                    "Row Count",
                    f"Current has {abs(diff):,} fewer rows ({current_count:,} vs {backup_count:,})",
                )

        except Exception as e:
            self.log_error("Row Count", f"Failed to compare row counts: {e}")

    def test_wallet_address_differences(self):
        """Test wallet address differences between files."""
        try:
            current_df = pl.read_csv(self.current_csv, infer_schema_length=0)
            backup_df = pl.read_csv(self.backup_csv, infer_schema_length=0)

            current_addresses = set(
                current_df.select("wallet_address").to_series().to_list()
            )
            backup_addresses = set(
                backup_df.select("wallet_address").to_series().to_list()
            )

            only_in_current = current_addresses - backup_addresses
            only_in_backup = backup_addresses - current_addresses
            common_addresses = current_addresses & backup_addresses

            if only_in_current:
                self.log_warning(
                    "New Addresses", f"{len(only_in_current)} addresses only in current"
                )
                if len(only_in_current) <= 5:
                    sample = list(only_in_current)[:5]
                    print(f"    Sample: {sample}")

            if only_in_backup:
                self.log_warning(
                    "Removed Addresses",
                    f"{len(only_in_backup)} addresses only in backup",
                )
                if len(only_in_backup) <= 5:
                    sample = list(only_in_backup)[:5]
                    print(f"    Sample: {sample}")

            if not only_in_current and not only_in_backup:
                self.log_pass(
                    f"Address Set - {len(common_addresses):,} addresses (no changes)"
                )
            else:
                self.log_pass(
                    f"Common Addresses - {len(common_addresses):,} addresses in both files"
                )

        except Exception as e:
            self.log_error("Address Differences", f"Failed to compare addresses: {e}")

    def test_allocation_differences(self):
        """Test allocation differences using both Polars and Python operations."""
        try:
            current_df = pl.read_csv(self.current_csv, infer_schema_length=0)
            backup_df = pl.read_csv(self.backup_csv, infer_schema_length=0)

            # Focus on addresses present in both files
            common_addresses = (
                current_df.select("wallet_address").to_series().to_list()
                if current_df.height <= backup_df.height
                else backup_df.select("wallet_address").to_series().to_list()
            )

            # Join on wallet address for comparison
            merged = current_df.join(
                backup_df.select(
                    [
                        "wallet_address",
                        "defi_hwave_wei",
                        "hwhype_bonus_hwave_wei",
                        "referral_bonus_hwave_wei",
                        "total_hwave_wei",
                    ]
                ),
                on="wallet_address",
                suffix="_backup",
            )

            wei_columns = [
                ("defi_hwave_wei", "DeFi Allocation"),
                ("hwhype_bonus_hwave_wei", "HWHYPE Bonus"),
                ("referral_bonus_hwave_wei", "Referral Bonus"),
                ("total_hwave_wei", "Total Allocation"),
            ]

            for col, test_name in wei_columns:
                current_col = col
                backup_col = f"{col}_backup"

                # Calculate differences using both methods
                # Method 1: Polars with Decimal
                diff_df = merged.with_columns(
                    [
                        (
                            pl.col(current_col).cast(pl.Decimal(38, 0))
                            - pl.col(backup_col).cast(pl.Decimal(38, 0))
                        ).alias("diff")
                    ]
                )

                polars_total_diff = diff_df.select("diff").sum().item()
                polars_total_diff_int = int(polars_total_diff)

                # Method 2: Python operations
                current_values = merged.select(current_col).to_series().to_list()
                backup_values = merged.select(backup_col).to_series().to_list()
                python_total_diff = sum(
                    int(c) - int(b) for c, b in zip(current_values, backup_values)
                )

                # Both methods should agree
                if polars_total_diff_int != python_total_diff:
                    self.log_error(
                        f"{test_name} Consistency",
                        f"Polars diff ({polars_total_diff_int}) != Python diff ({python_total_diff})",
                    )

                # Count non-zero differences
                non_zero_diffs = sum(
                    1 for c, b in zip(current_values, backup_values) if int(c) != int(b)
                )

                if python_total_diff == 0:
                    self.log_pass(f"{test_name} - No differences")
                else:
                    # Convert to HWAVE for readability
                    hwave_diff = python_total_diff / 10**18
                    if abs(hwave_diff) >= 1:
                        self.log_warning(
                            test_name,
                            f"Net change: {hwave_diff:+,.6f} HWAVE ({non_zero_diffs:,} addresses changed)",
                        )
                    else:
                        self.log_warning(
                            test_name,
                            f"Net change: {python_total_diff:+,} wei ({non_zero_diffs:,} addresses changed)",
                        )

                # Find addresses with largest changes
                if non_zero_diffs > 0:
                    diff_data = [
                        {
                            "address": addr,
                            "current": int(c),
                            "backup": int(b),
                            "diff": int(c) - int(b),
                        }
                        for addr, c, b in zip(
                            merged.select("wallet_address").to_series().to_list(),
                            current_values,
                            backup_values,
                        )
                        if int(c) != int(b)
                    ]

                    # Sort by absolute difference
                    diff_data.sort(key=lambda x: abs(x["diff"]), reverse=True)

                    print(f"    Top 3 changes for {test_name}:")
                    for i, item in enumerate(diff_data[:3]):
                        diff_hwave = item["diff"] / 10**18
                        print(
                            f"      {i+1}. {item['address'][:10]}... {diff_hwave:+,.6f} HWAVE"
                        )

        except Exception as e:
            self.log_error(
                "Allocation Differences", f"Failed to compare allocations: {e}"
            )

    def test_wave_column_differences(self):
        """Test wave-based column differences (defi_wave, referral_bonus_wave, etc.) using both implementations."""
        try:
            current_df = pl.read_csv(self.current_csv, infer_schema_length=0)
            backup_df = pl.read_csv(self.backup_csv, infer_schema_length=0)

            # Focus on addresses present in both files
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

            wave_columns = [
                ("defi_wave", "DeFi Wave"),
                ("referral_bonus_wave", "Referral Bonus Wave"),
                ("referral_code_bonus_wave", "Referral Code Bonus Wave"),
                ("community_bonus_wave", "Community Bonus Wave"),
                ("total_wave", "Total Wave"),
            ]

            for col, test_name in wave_columns:
                current_col = col
                backup_col = f"{col}_backup"

                # Calculate differences using both methods
                # Method 1: Polars with Decimal(None, 6) for floating point precision
                diff_df = merged.with_columns(
                    [
                        (
                            pl.col(current_col).cast(pl.Decimal(None, 6))
                            - pl.col(backup_col).cast(pl.Decimal(None, 6))
                        ).alias("diff")
                    ]
                )

                polars_total_diff = diff_df.select("diff").sum().item()
                polars_total_diff_float = float(polars_total_diff)

                # Method 2: Python operations with float
                current_values = merged.select(current_col).to_series().to_list()
                backup_values = merged.select(backup_col).to_series().to_list()
                python_total_diff = sum(
                    float(c or 0) - float(b or 0)
                    for c, b in zip(current_values, backup_values)
                )

                # Both methods should be close (within floating point precision)
                if abs(polars_total_diff_float - python_total_diff) > 1e-6:
                    self.log_error(
                        f"{test_name} Consistency",
                        f"Polars diff ({polars_total_diff_float}) != Python diff ({python_total_diff}) (diff: {abs(polars_total_diff_float - python_total_diff)})",
                    )

                # Count non-zero differences (with tolerance for floating point precision)
                non_zero_diffs = sum(
                    1
                    for c, b in zip(current_values, backup_values)
                    if abs(float(c or 0) - float(b or 0)) > 1e-10
                )

                if abs(python_total_diff) < 1e-6:
                    self.log_pass(f"{test_name} - No significant differences")
                else:
                    self.log_warning(
                        test_name,
                        f"Net change: {python_total_diff:+,.6f} WAVE ({non_zero_diffs:,} addresses changed)",
                    )

                # Find addresses with largest changes
                if non_zero_diffs > 0:
                    diff_data = [
                        {
                            "address": addr,
                            "current": float(c or 0),
                            "backup": float(b or 0),
                            "diff": float(c or 0) - float(b or 0),
                        }
                        for addr, c, b in zip(
                            merged.select("wallet_address").to_series().to_list(),
                            current_values,
                            backup_values,
                        )
                        if abs(float(c or 0) - float(b or 0)) > 1e-10
                    ]

                    # Sort by absolute difference
                    diff_data.sort(key=lambda x: abs(x["diff"]), reverse=True)

                    if len(diff_data) > 0:
                        print(f"    Top 3 changes for {test_name}:")
                        for i, item in enumerate(diff_data[:3]):
                            print(
                                f"      {i+1}. {item['address'][:10]}... {item['diff']:+,.6f} WAVE"
                            )

        except Exception as e:
            self.log_error(
                "Wave Column Differences", f"Failed to compare wave columns: {e}"
            )

    def test_sybil_differences(self):
        """Test sybil flag differences between files."""
        try:
            current_df = pl.read_csv(self.current_csv, infer_schema_length=0)
            backup_df = pl.read_csv(self.backup_csv, infer_schema_length=0)

            # Join on wallet address
            merged = current_df.join(
                backup_df.select(["wallet_address", "is_sybil"]),
                on="wallet_address",
                suffix="_backup",
            )

            # Find differences in sybil status
            sybil_changes = merged.filter(
                pl.col("is_sybil") != pl.col("is_sybil_backup")
            )

            if sybil_changes.height == 0:
                self.log_pass("Sybil Status - No changes")
            else:
                newly_sybil = sybil_changes.filter(
                    (pl.col("is_sybil") == "true")
                    & (pl.col("is_sybil_backup") == "false")
                ).height

                no_longer_sybil = sybil_changes.filter(
                    (pl.col("is_sybil") == "false")
                    & (pl.col("is_sybil_backup") == "true")
                ).height

                self.log_warning(
                    "Sybil Status",
                    f"{sybil_changes.height} changes: {newly_sybil} newly marked, {no_longer_sybil} unmarked",
                )

        except Exception as e:
            self.log_error("Sybil Differences", f"Failed to compare sybil status: {e}")

    def test_hwhype_eligibility_differences(self):
        """Test HWHYPE eligibility differences between files."""
        try:
            current_df = pl.read_csv(self.current_csv, infer_schema_length=0)
            backup_df = pl.read_csv(self.backup_csv, infer_schema_length=0)

            # Join on wallet address
            merged = current_df.join(
                backup_df.select(["wallet_address", "hwhype_bonus_eligibility"]),
                on="wallet_address",
                suffix="_backup",
            )

            # Find differences in HWHYPE eligibility
            eligibility_changes = merged.filter(
                pl.col("hwhype_bonus_eligibility")
                != pl.col("hwhype_bonus_eligibility_backup")
            )

            if eligibility_changes.height == 0:
                self.log_pass("HWHYPE Eligibility - No changes")
            else:
                newly_eligible = eligibility_changes.filter(
                    (pl.col("hwhype_bonus_eligibility") == "true")
                    & (pl.col("hwhype_bonus_eligibility_backup") == "false")
                ).height

                no_longer_eligible = eligibility_changes.filter(
                    (pl.col("hwhype_bonus_eligibility") == "false")
                    & (pl.col("hwhype_bonus_eligibility_backup") == "true")
                ).height

                self.log_warning(
                    "HWHYPE Eligibility",
                    f"{eligibility_changes.height} changes: {newly_eligible} newly eligible, {no_longer_eligible} no longer eligible",
                )

        except Exception as e:
            self.log_error(
                "HWHYPE Eligibility", f"Failed to compare HWHYPE eligibility: {e}"
            )

    def test_summary_statistics(self):
        """Test summary statistics comparison using both implementations."""
        try:
            current_df = pl.read_csv(self.current_csv, infer_schema_length=0)
            backup_df = pl.read_csv(self.backup_csv, infer_schema_length=0)

            print(f"\n{'='*60}")
            print("SUMMARY STATISTICS COMPARISON")
            print(f"{'='*60}")

            wei_columns = [
                ("defi_hwave_wei", "DeFi Allocation"),
                ("hwhype_bonus_hwave_wei", "HWHYPE Bonus"),
                ("referral_bonus_hwave_wei", "Referral Bonus"),
                ("total_hwave_wei", "Total Allocation"),
            ]

            for col, description in wei_columns:
                # Method 1: Polars with Decimal
                current_total_polars = current_df.select(
                    pl.col(col).cast(pl.Decimal(38, 0)).sum()
                ).item()
                backup_total_polars = backup_df.select(
                    pl.col(col).cast(pl.Decimal(38, 0)).sum()
                ).item()

                # Method 2: Python operations
                current_total_python = sum(
                    int(x) for x in current_df.select(col).to_series().to_list()
                )
                backup_total_python = sum(
                    int(x) for x in backup_df.select(col).to_series().to_list()
                )

                # Verify consistency
                if int(current_total_polars) != current_total_python:
                    self.log_error(
                        f"{description} Current Consistency",
                        f"Polars ({int(current_total_polars)}) != Python ({current_total_python})",
                    )

                if int(backup_total_polars) != backup_total_python:
                    self.log_error(
                        f"{description} Backup Consistency",
                        f"Polars ({int(backup_total_polars)}) != Python ({backup_total_python})",
                    )

                # Calculate difference
                diff_wei = current_total_python - backup_total_python
                diff_hwave = diff_wei / 10**18

                # Format output
                current_hwave = current_total_python / 10**18
                backup_hwave = backup_total_python / 10**18

                print(f"\n{description}:")
                print(f"  Current: {current_hwave:>15,.2f} HWAVE")
                print(f"  Backup:  {backup_hwave:>15,.2f} HWAVE")
                if diff_hwave != 0:
                    print(f"  Diff:    {diff_hwave:>+15,.6f} HWAVE")
                else:
                    print(f"  Diff:    {diff_hwave:>15,.6f} HWAVE")

        except Exception as e:
            self.log_error("Summary Statistics", f"Failed to calculate summary: {e}")


def main():
    """Main test runner."""
    tests = CSVComparisonTests()
    success = tests.run_all_tests()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
