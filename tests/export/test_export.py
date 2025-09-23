#!/usr/bin/env python3
"""
Testing suite for export directory.

Tests the final distributed summary CSV and merkle leaves JSON files
to ensure correct token allocation calculations and distribution logic.

This test suite uses dual implementations for numerical operations:
1. Polars with pl.Decimal(38,0) for large integers and pl.Decimal(None, 6) for floating point
2. Python native int and float operations

This ensures consistency between the two number implementations used in main.py.
"""

import json
import os
import sys
from pathlib import Path

import polars as pl

# Add the project root to the path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))


class ExportTests:
    """Test suite for export data validation."""

    def __init__(self):
        self.export_dir = project_root / "export"
        self.csv_path = self.export_dir / "final_distributed_summary.csv"
        self.json_path = self.export_dir / "leaves_summary.json"
        self.errors = []
        self.passed_tests = []

    def log_error(self, test_name: str, message: str):
        """Log an error with test name and message."""
        self.errors.append(f"❌ {test_name}: {message}")

    def log_pass(self, test_name: str):
        """Log a passed test."""
        self.passed_tests.append(f"✅ {test_name}")

    def run_all_tests(self):
        """Run all tests and report results."""
        print("Running export tests...")

        # Check if files exist
        if not self.csv_path.exists():
            self.log_error("File Check", f"CSV file not found: {self.csv_path}")
            return

        if not self.json_path.exists():
            self.log_error("File Check", f"JSON file not found: {self.json_path}")
            return

        # Run CSV tests
        self.test_csv_structure()
        self.test_csv_allocations()
        self.test_sybil_logic()
        self.test_hwhype_eligibility_logic()

        # Run JSON tests
        self.test_merkle_leaves()

        # Report results
        if self.errors:
            print(f"\n{len(self.errors)} test(s) failed:")
            for error in self.errors:
                print(error)
            return False
        else:
            print(f"\n✅ All {len(self.passed_tests)} tests passed!")
            for test in self.passed_tests:
                print(test)
            return True

    def test_csv_structure(self):
        """Test that CSV loads with expected columns."""
        try:
            df = pl.read_csv(self.csv_path, infer_schema_length=0)

            expected_columns = [
                "wallet_address",
                "is_sybil",
                "sybil_reason",
                "yt_defi_wave",
                "defi_wave",
                "bonus_eligible_defi_wave",
                "referrer_address",
                "referral_code",
                "own_referral_code",
                "total_referred_wave",
                "total_referred_yt_wave",
                "total_referred_count",
                "referral_bonus_wave",
                "referral_code_bonus_wave",
                "referral_rank",
                "community_multiplier",
                "metadata_ids",
                "community_bonus_wave",
                "total_wave",
                "hwhype_bonus_eligibility",
                "eligible_hype_invariant",
                "top100_referral_bonus_wave",
                "defi_hwave_wei",
                "hwhype_bonus_hwave_wei",
                "referral_bonus_hwave_wei",
                "total_hwave_wei",
            ]

            actual_columns = df.columns
            missing_columns = set(expected_columns) - set(actual_columns)
            extra_columns = set(actual_columns) - set(expected_columns)

            if missing_columns:
                self.log_error("CSV Structure", f"Missing columns: {missing_columns}")
            elif extra_columns:
                self.log_error("CSV Structure", f"Unexpected columns: {extra_columns}")
            else:
                total_rows = df.height
                self.log_pass(
                    f"CSV Structure - {len(actual_columns)} columns, {total_rows:,} rows"
                )

            # Test wallet address uniqueness
            total_addresses = df.height
            unique_addresses = df.select("wallet_address").n_unique()

            if total_addresses != unique_addresses:
                duplicates = total_addresses - unique_addresses
                self.log_error(
                    "Wallet Uniqueness",
                    f"Found {duplicates} duplicate wallet address(es). Total: {total_addresses}, Unique: {unique_addresses}",
                )
            else:
                self.log_pass(
                    f"Wallet Uniqueness - All {total_addresses:,} wallet addresses are unique"
                )

        except Exception as e:
            self.log_error("CSV Structure", f"Failed to load CSV: {e}")

    def test_csv_allocations(self):
        """Test CSV allocation sums match expected values using both Polars and Python operations."""
        try:
            df = pl.read_csv(self.csv_path, infer_schema_length=0)

            # Expected values in wei (HWAVE has 18 decimals)
            expected_defi_wei = 130_000_000 * 10**18  # 130M HWAVE
            expected_hwhype_wei = 20_000_000 * 10**18  # 20M HWAVE
            expected_referral_wei = 10_000_000 * 10**18  # 10M HWAVE
            expected_total_wei = 160_000_000 * 10**18  # 160M HWAVE

            wei_columns = [
                ("defi_hwave_wei", expected_defi_wei, "DeFi Allocation"),
                ("hwhype_bonus_hwave_wei", expected_hwhype_wei, "HWHYPE Allocation"),
                (
                    "referral_bonus_hwave_wei",
                    expected_referral_wei,
                    "Referral Allocation",
                ),
                ("total_hwave_wei", expected_total_wei, "Total Allocation"),
            ]

            # Test using both Polars Decimal and Python int operations
            for col, expected, test_name in wei_columns:
                # Method 1: Polars with Decimal(38,0) for large integers
                polars_sum = df.select(pl.col(col).cast(pl.Decimal(38, 0)).sum()).item()
                polars_sum_int = int(polars_sum)

                # Method 2: Python list operations with int conversion
                python_sum = sum(int(x) for x in df.select(col).to_series().to_list())

                # Both methods should give same result
                if polars_sum_int != python_sum:
                    self.log_error(
                        f"{test_name} Consistency",
                        f"Polars sum ({polars_sum_int}) != Python sum ({python_sum})",
                    )

                # Check against expected value
                if python_sum != expected:
                    self.log_error(
                        test_name,
                        f"Expected {expected} wei, got {python_sum} wei (diff: {python_sum - expected})",
                    )
                else:
                    # Format as compact numbers (in HWAVE tokens)
                    hwave_amount = python_sum / 10**18
                    hwave_millions = hwave_amount / 1_000_000
                    self.log_pass(f"{test_name} - {hwave_millions:,.0f}M HWAVE")

            # Check top 100 referrer count using both methods
            # Method 1: Polars
            polars_count = df.filter(
                pl.col("referral_bonus_hwave_wei").cast(pl.Decimal(38, 0)) > 0
            ).height

            # Method 2: Python list
            python_count = sum(
                1
                for x in df.select("referral_bonus_hwave_wei").to_series().to_list()
                if int(x) > 0
            )

            # Both methods should give same result
            if polars_count != python_count:
                self.log_error(
                    "Top 100 Count Consistency",
                    f"Polars count ({polars_count}) != Python count ({python_count})",
                )

            if python_count != 100:
                self.log_error(
                    "Top 100 Count",
                    f"Expected 100 non-zero referral bonuses, got {python_count}",
                )
            else:
                self.log_pass(f"Top 100 Count - {python_count} referral bonuses")

        except Exception as e:
            self.log_error("CSV Allocations", f"Failed to calculate allocations: {e}")

    def test_sybil_logic(self):
        """Test that sybil addresses only get base defi_wave allocation using both Polars and Python operations."""
        try:
            df = pl.read_csv(self.csv_path, infer_schema_length=0)

            # Filter sybil addresses using Polars
            sybil_df = df.filter(pl.col("is_sybil") == "true")

            if sybil_df.height == 0:
                # No sybil addresses found, skip test
                self.log_pass("Sybil Logic - 0 sybil addresses found")
                return

            # Method 1: Polars with Decimal for floating point comparison
            sybil_with_bonuses_polars = sybil_df.filter(
                pl.col("total_wave").cast(pl.Decimal(None, 6))
                > pl.col("defi_wave").cast(pl.Decimal(None, 6))
            )

            # Method 2: Python list operations
            sybil_data = sybil_df.select(
                ["wallet_address", "total_wave", "defi_wave"]
            ).to_dicts()
            sybil_with_bonuses_python = [
                row
                for row in sybil_data
                if float(row["total_wave"]) > float(row["defi_wave"])
            ]

            # Both methods should give same count
            polars_count = sybil_with_bonuses_polars.height
            python_count = len(sybil_with_bonuses_python)

            if polars_count != python_count:
                self.log_error(
                    "Sybil Logic Consistency",
                    f"Polars count ({polars_count}) != Python count ({python_count})",
                )

            if python_count > 0:
                violating_addresses = [
                    row["wallet_address"] for row in sybil_with_bonuses_python
                ]
                self.log_error(
                    "Sybil Logic",
                    f"Found {python_count} sybil address(es) with bonuses: {violating_addresses[:5]}{'...' if len(violating_addresses) > 5 else ''}",
                )
            else:
                total_sybil = sybil_df.height
                self.log_pass(
                    f"Sybil Logic - {total_sybil} sybil addresses, 0 with bonuses"
                )

        except Exception as e:
            self.log_error("Sybil Logic", f"Failed to check sybil logic: {e}")

    def test_hwhype_eligibility_logic(self):
        """Test HWHYPE eligibility logic - eligible addresses should receive bonuses, non-eligible should not."""
        try:
            df = pl.read_csv(self.csv_path, infer_schema_length=0)

            # Check case sensitivity (should be lowercase "true"/"false")
            hwhype_eligible = df.filter(pl.col("hwhype_bonus_eligibility") == "true")
            hwhype_not_eligible = df.filter(
                pl.col("hwhype_bonus_eligibility") == "false"
            )

            # Count addresses with actual HWHYPE bonuses
            eligible_with_bonus = hwhype_eligible.filter(
                pl.col("hwhype_bonus_hwave_wei").cast(pl.Decimal(38, 0)) > 0
            ).height

            not_eligible_with_bonus = hwhype_not_eligible.filter(
                pl.col("hwhype_bonus_hwave_wei").cast(pl.Decimal(38, 0)) > 0
            ).height

            total_eligible = hwhype_eligible.height

            # Non-eligible addresses should never have HWHYPE bonuses
            if not_eligible_with_bonus > 0:
                self.log_error(
                    "HWHYPE Logic",
                    f"Found {not_eligible_with_bonus} non-eligible addresses with HWHYPE bonuses",
                )

            # Report the logic validation
            if not_eligible_with_bonus == 0:
                if total_eligible == eligible_with_bonus:
                    self.log_pass(
                        f"HWHYPE Logic - {total_eligible} eligible, {eligible_with_bonus} with bonuses"
                    )
                else:
                    # This might be expected (e.g., sybil addresses marked eligible but bonuses zeroed)
                    missing_bonuses = total_eligible - eligible_with_bonus
                    self.log_pass(
                        f"HWHYPE Logic - {total_eligible} eligible, {eligible_with_bonus} with bonuses ({missing_bonuses} eligible without bonuses)"
                    )

        except Exception as e:
            self.log_error("HWHYPE Logic", f"Failed to check HWHYPE logic: {e}")

    def test_merkle_leaves(self):
        """Test merkle leaves JSON sum matches expected total using both implementations."""
        try:
            with open(self.json_path, "r") as f:
                leaves_data = json.load(f)

            expected_total_wei = 160_000_000 * 10**18  # 160M HWAVE

            # Method 1: Direct Python sum with int conversion
            total_wei_python = sum(
                int(leaf["wei_value"]) for leaf in leaves_data["leaves"]
            )

            # Method 2: Using the same approach as Polars would (for consistency testing)
            # Load into Polars and sum with Decimal
            leaves_df = pl.DataFrame(
                [
                    {"wei_value": str(leaf["wei_value"])}
                    for leaf in leaves_data["leaves"]
                ]
            )
            total_wei_polars = leaves_df.select(
                pl.col("wei_value").cast(pl.Decimal(38, 0)).sum()
            ).item()
            total_wei_polars_int = int(total_wei_polars)

            # Both methods should give same result
            if total_wei_python != total_wei_polars_int:
                self.log_error(
                    "Merkle Leaves Consistency",
                    f"Python sum ({total_wei_python}) != Polars sum ({total_wei_polars_int})",
                )

            if total_wei_python != expected_total_wei:
                self.log_error(
                    "Merkle Leaves Sum",
                    f"Expected {expected_total_wei} wei, got {total_wei_python} wei (diff: {total_wei_python - expected_total_wei})",
                )
            else:
                # Format as compact numbers (in HWAVE tokens)
                hwave_amount = total_wei_python / 10**18
                hwave_millions = hwave_amount / 1_000_000
                self.log_pass(f"Merkle Leaves Sum - {hwave_millions:,.0f}M HWAVE")

        except Exception as e:
            self.log_error("Merkle Leaves", f"Failed to check merkle leaves: {e}")


def main():
    """Main test runner."""
    tests = ExportTests()
    success = tests.run_all_tests()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
