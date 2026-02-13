#!/usr/bin/env python3
"""
Demo script to show test failure output
"""

import sys
from pathlib import Path

import polars as pl
from test_export import ExportTests

# Add the project root to the path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))


class DemoFailureTests(ExportTests):
    """Demo class that modifies one test to fail."""

    def test_csv_allocations(self):
        """Modified test that will fail on purpose."""
        try:
            df = pl.read_csv(self.csv_path, infer_schema_length=0)

            # Expected values in wei (HWAVE has 18 decimals) - MODIFIED TO FAIL
            expected_defi_wei = 999_000_000 * 10**18  # Wrong value on purpose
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
                else:
                    self.log_pass(f"{test_name} Consistency - Polars vs Python")

                # Check against expected value
                if python_sum != expected:
                    self.log_error(
                        test_name,
                        f"Expected {expected} wei, got {python_sum} wei (diff: {python_sum - expected})",
                    )
                else:
                    self.log_pass(f"{test_name} - Sum validation")

            # Rest of the test...
            polars_count = df.filter(
                pl.col("referral_bonus_hwave_wei").cast(pl.Decimal(38, 0)) > 0
            ).height
            python_count = sum(
                1
                for x in df.select("referral_bonus_hwave_wei").to_series().to_list()
                if int(x) > 0
            )

            if polars_count != python_count:
                self.log_error(
                    "Top 100 Count Consistency",
                    f"Polars count ({polars_count}) != Python count ({python_count})",
                )
            else:
                self.log_pass("Top 100 Count Consistency - Polars vs Python")

            if python_count != 100:
                self.log_error(
                    "Top 100 Count",
                    f"Expected 100 non-zero referral bonuses, got {python_count}",
                )
            else:
                self.log_pass("Top 100 Count - Exactly 100 referral bonuses")

        except Exception as e:
            self.log_error("CSV Allocations", f"Failed to calculate allocations: {e}")


def main():
    """Main test runner."""
    tests = DemoFailureTests()
    success = tests.run_all_tests()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
