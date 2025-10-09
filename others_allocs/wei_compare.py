#!/usr/bin/env python3
"""
Wei-based allocation comparison script.

Compares allocation data between different implementations:
- Yonas (reference): export/final_distributed_summary.csv
- Callan: others_allocs/src/callan.csv
- Nam: others_allocs/src/nampham.csv

Performs comprehensive validation including:
- Sum tests to validate total allocations match expected values
- Difference analysis between implementations
- Wallet overlap analysis
- Decimal precision handling for accurate comparisons

Uses dual implementations (Polars Decimal + Python native) for numerical consistency.
"""

import polars as pl
import os
import shutil
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple
from decimal import Decimal

# Configuration
TEST_WALLET = "0xaf7fd67ae6b3e25f83291d5600fbe3b776eea4d3".lower()
THRESHOLD_WEI = int(
    Decimal("0.0000") * Decimal("1000000000000000000")
)  # 0.0001 HWAVE in wei
MAJOR_DIFF_THRESHOLD_WEI = int(
    Decimal("0.0") * Decimal("1000000000000000000")
)  # 0.01 HWAVE in wei
OUTPUT_DIR = "logs/wei_comparison_logs"

# Expected allocation totals in wei (HWAVE has 18 decimals)
EXPECTED_TOTALS = {
    "defi_wei": int(
        Decimal("130000000") * Decimal("1000000000000000000")
    ),  # 130M HWAVE
    "hwhype_wei": int(
        Decimal("20000000") * Decimal("1000000000000000000")
    ),  # 20M HWAVE
    "referral_wei": int(
        Decimal("10000000") * Decimal("1000000000000000000")
    ),  # 10M HWAVE
    "total_wei": int(
        Decimal("160000000") * Decimal("1000000000000000000")
    ),  # 160M HWAVE
}


class AllocationComparison:
    """Main comparison class for allocation validation."""

    def __init__(self):
        self.output_dir = Path(OUTPUT_DIR)
        self.errors = []
        self.passed_tests = []

    def setup_output_dir(self):
        """Setup and clean the output directory for logs."""
        if self.output_dir.exists():
            shutil.rmtree(self.output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        print(f"Output directory initialized: {self.output_dir}")

    def log_error(self, test_name: str, message: str):
        """Log an error with test name and message."""
        error_msg = f"❌ {test_name}: {message}"
        self.errors.append(error_msg)
        print(error_msg)

    def log_pass(self, test_name: str):
        """Log a passed test."""
        pass_msg = f"✅ {test_name}"
        self.passed_tests.append(pass_msg)
        print(pass_msg)

    def log_to_file(self, filename: str, content: str):
        """Write content to a log file in the output directory."""
        filepath = self.output_dir / filename
        with open(filepath, "w") as f:
            f.write(content)
        print(f"Log written: {filepath}")

    def load_yonas_data(self) -> pl.DataFrame:
        """Load and process Yonas's allocation data (reference)."""
        try:
            df = pl.read_csv(
                "export/final_distributed_summary.csv", infer_schema_length=0
            )

            processed = df.select(
                pl.col("wallet_address").str.to_lowercase().alias("wallet"),
                pl.col("defi_hwave_wei").cast(pl.Decimal(38, 0)).alias("defi_wei"),
                pl.col("hwhype_bonus_hwave_wei")
                .cast(pl.Decimal(38, 0))
                .alias("hwhype_wei"),
                pl.col("referral_bonus_hwave_wei")
                .cast(pl.Decimal(38, 0))
                .alias("referral_wei"),
                pl.col("total_hwave_wei").cast(pl.Decimal(38, 0)).alias("total_wei"),
            ).filter(
                pl.col("total_wei") > 0  # Exclude zero allocations
            )

            print(f"Yonas data loaded: {processed.shape[0]:,} wallets")
            return processed

        except Exception as e:
            self.log_error("Load Yonas Data", f"Failed to load: {e}")
            return pl.DataFrame()

    def load_callan_data(self) -> pl.DataFrame:
        """Load and process Callan's allocation data."""
        try:
            df = pl.read_csv("others_allocs/src/callan.csv", infer_schema_length=0)

            processed = df.select(
                pl.col("account").str.to_lowercase().alias("wallet"),
                pl.col("defiAllocation").cast(pl.Decimal(38, 0)).alias("defi_wei"),
                pl.col("hwhypeAllocation").cast(pl.Decimal(38, 0)).alias("hwhype_wei"),
                pl.col("top100Allocation")
                .cast(pl.Decimal(38, 0))
                .alias("referral_wei"),
                pl.col("totalHwaveWei").cast(pl.Decimal(38, 0)).alias("total_wei"),
            ).filter(
                pl.col("total_wei") > 0  # Exclude zero allocations
            )

            print(f"Callan data loaded: {processed.shape[0]:,} wallets")
            return processed

        except Exception as e:
            self.log_error("Load Callan Data", f"Failed to load: {e}")
            return pl.DataFrame()

    def load_nam_data(self) -> pl.DataFrame:
        """Load and process Nam's allocation data."""
        try:
            df = pl.read_csv("others_allocs/src/nampham.csv", infer_schema_length=0)

            processed = df.select(
                pl.col("address").str.to_lowercase().alias("wallet"),
                pl.col("defi_allocation").cast(pl.Decimal(38, 0)).alias("defi_wei"),
                pl.col("hwhype_bonus_allocation")
                .cast(pl.Decimal(38, 0))
                .alias("hwhype_wei"),
                pl.col("referral_bonus_top100_allocation")
                .cast(pl.Decimal(38, 0))
                .alias("referral_wei"),
                pl.col("allocation").cast(pl.Decimal(38, 0)).alias("total_wei"),
            ).filter(
                pl.col("total_wei") > 0  # Exclude zero allocations
            )

            print(f"Nam data loaded: {processed.shape[0]:,} wallets")
            return processed

        except Exception as e:
            self.log_error("Load Nam Data", f"Failed to load: {e}")
            return pl.DataFrame()

    def test_allocation_sums(self, df: pl.DataFrame, name: str):
        """Test allocation sums using both Polars and Python operations."""
        test_columns = [
            ("defi_wei", EXPECTED_TOTALS["defi_wei"], "DeFi Allocation"),
            ("hwhype_wei", EXPECTED_TOTALS["hwhype_wei"], "HWHYPE Allocation"),
            ("referral_wei", EXPECTED_TOTALS["referral_wei"], "Referral Allocation"),
            ("total_wei", EXPECTED_TOTALS["total_wei"], "Total Allocation"),
        ]

        for col, expected, test_name in test_columns:
            if col not in df.columns:
                self.log_error(f"{name} {test_name}", f"Column {col} not found")
                continue

            # Method 1: Polars with Decimal(38,0) for large integers
            polars_sum = df.select(pl.col(col).sum()).item()
            polars_sum_int = int(polars_sum)

            # Method 2: Python list operations with int conversion
            python_values = df.select(col).to_series().to_list()
            python_sum = sum(int(x) for x in python_values)

            # Both methods should give same result
            if polars_sum_int != python_sum:
                self.log_error(
                    f"{name} {test_name} Consistency",
                    f"Polars sum ({polars_sum_int}) != Python sum ({python_sum})",
                )

            # Check against expected value
            difference = python_sum - expected
            if difference != 0:
                hwave_diff = Decimal(str(difference)) / Decimal("1000000000000000000")
                self.log_error(
                    f"{name} {test_name}",
                    f"Expected {expected} wei, got {python_sum} wei (diff: {difference} wei = {hwave_diff:,.6f} HWAVE)",
                )
            else:
                # Format as compact numbers (in HWAVE tokens)
                hwave_amount = Decimal(str(python_sum)) / Decimal("1000000000000000000")
                hwave_millions = hwave_amount / Decimal("1000000")
                self.log_pass(f"{name} {test_name} - {hwave_millions:,.0f}M HWAVE")

    def analyze_wallet_overlap(
        self, yonas_df: pl.DataFrame, callan_df: pl.DataFrame, nam_df: pl.DataFrame
    ):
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
                content += f"  DeFi Wei: {row['defi_wei']}\n"
                content += f"  HWHYPE Wei: {row['hwhype_wei']}\n"
                content += f"  Referral Wei: {row['referral_wei']}\n"
                content += f"  Total Wei: {row['total_wei']}\n\n"
            self.log_to_file("missing_wallets_callan.txt", content)

        if missing_in_nam:
            missing_nam_data = yonas_df.filter(
                pl.col("wallet").is_in(list(missing_in_nam))
            )
            content = f"MISSING WALLETS IN NAM ({len(missing_in_nam)} wallets)\n"
            content += "=" * 50 + "\n\n"
            for row in missing_nam_data.to_dicts():
                content += f"Wallet: {row['wallet']}\n"
                content += f"  DeFi Wei: {row['defi_wei']}\n"
                content += f"  HWHYPE Wei: {row['hwhype_wei']}\n"
                content += f"  Referral Wei: {row['referral_wei']}\n"
                content += f"  Total Wei: {row['total_wei']}\n\n"
            self.log_to_file("missing_wallets_nam.txt", content)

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
        self.log_to_file("overlap_summary.txt", summary)
        print(summary)

    def compare_allocations(
        self, yonas_df: pl.DataFrame, other_df: pl.DataFrame, other_name: str
    ):
        """Compare allocations between yonas and another dataset."""
        print(f"\n=== COMPARING YONAS vs {other_name.upper()} ===")

        # Merge datasets for comparison
        merged = yonas_df.join(
            other_df, on="wallet", suffix=f"_{other_name}", how="inner"
        )

        if merged.height == 0:
            self.log_error(f"Compare {other_name}", "No common wallets found")
            return

        # Calculate differences for each allocation type
        columns_to_compare = ["defi_wei", "hwhype_wei", "referral_wei", "total_wei"]

        diff_columns = []
        for col in columns_to_compare:
            diff_col = f"{col}_diff"
            merged = merged.with_columns(
                (pl.col(col) - pl.col(f"{col}_{other_name}")).alias(diff_col)
            )
            diff_columns.append(diff_col)

        # Find significant differences (any allocation type)
        threshold_filter = None
        major_filter = None

        for diff_col in diff_columns:
            abs_diff = pl.col(diff_col).abs()
            threshold_condition = abs_diff > THRESHOLD_WEI  # Direct wei comparison
            major_condition = (
                abs_diff > MAJOR_DIFF_THRESHOLD_WEI
            )  # Direct wei comparison

            if threshold_filter is None:
                threshold_filter = threshold_condition
                major_filter = major_condition
            else:
                threshold_filter = threshold_filter | threshold_condition
                major_filter = major_filter | major_condition

        threshold_diffs = merged.filter(threshold_filter)
        major_diffs = merged.filter(major_filter)

        # Log threshold differences with consolidated table format
        if threshold_diffs.height > 0:
            content = f"THRESHOLD DIFFERENCES: YONAS vs {other_name.upper()}\n"
            content += f"Threshold: {THRESHOLD_WEI} wei ({Decimal(str(THRESHOLD_WEI)) / Decimal('1000000000000000000'):.6f} HWAVE), Found: {threshold_diffs.height} wallets\n"
            content += "=" * 60 + "\n\n"

            for row in threshold_diffs.to_dicts():
                wallet = row["wallet"]
                content += f"Wallet: {wallet}\n"
                content += "=" * 30 + "\n"

                # Create consolidated table with Yonas, Other, and Difference rows
                consolidated_data = pl.DataFrame(
                    {
                        "source": [
                            "Yonas",
                            other_name.title(),
                            f"Diff (Yonas-{other_name.title()})",
                        ],
                        "defi_allocation": [
                            (
                                Decimal(str(row["defi_wei"]))
                                / Decimal("1000000000000000000")
                            ),
                            (
                                Decimal(str(row[f"defi_wei_{other_name}"]))
                                / Decimal("1000000000000000000")
                            ),
                            (
                                Decimal(str(row["defi_wei_diff"]))
                                / Decimal("1000000000000000000")
                            ),
                        ],
                        "hwhype_allocation": [
                            (
                                Decimal(str(row["hwhype_wei"]))
                                / Decimal("1000000000000000000")
                            ),
                            (
                                Decimal(str(row[f"hwhype_wei_{other_name}"]))
                                / Decimal("1000000000000000000")
                            ),
                            (
                                Decimal(str(row["hwhype_wei_diff"]))
                                / Decimal("1000000000000000000")
                            ),
                        ],
                        "referral_allocation": [
                            (
                                Decimal(str(row["referral_wei"]))
                                / Decimal("1000000000000000000")
                            ),
                            (
                                Decimal(str(row[f"referral_wei_{other_name}"]))
                                / Decimal("1000000000000000000")
                            ),
                            (
                                Decimal(str(row["referral_wei_diff"]))
                                / Decimal("1000000000000000000")
                            ),
                        ],
                        "total_allocation": [
                            (
                                Decimal(str(row["total_wei"]))
                                / Decimal("1000000000000000000")
                            ),
                            (
                                Decimal(str(row[f"total_wei_{other_name}"]))
                                / Decimal("1000000000000000000")
                            ),
                            (
                                Decimal(str(row["total_wei_diff"]))
                                / Decimal("1000000000000000000")
                            ),
                        ],
                    }
                ).with_columns(
                    pl.col("defi_allocation").round(10).cast(pl.Decimal(None, 10)),
                    pl.col("hwhype_allocation").round(10).cast(pl.Decimal(None, 10)),
                    pl.col("referral_allocation").round(10).cast(pl.Decimal(None, 10)),
                    pl.col("total_allocation").round(10).cast(pl.Decimal(None, 10)),
                )

                content += f"{consolidated_data}\n"
                content += "-" * 60 + "\n\n"

            self.log_to_file(f"threshold_diffs_yonas_vs_{other_name}.txt", content)

            # Log major differences with consolidated table format
        if major_diffs.height > 0:
            content = f"MAJOR DIFFERENCES: YONAS vs {other_name.upper()}\n"
            content += f"Major Threshold: {MAJOR_DIFF_THRESHOLD_WEI} wei ({Decimal(str(MAJOR_DIFF_THRESHOLD_WEI)) / Decimal('1000000000000000000'):.6f} HWAVE), Found: {major_diffs.height} wallets\n"
            content += "=" * 60 + "\n\n"

            for row in major_diffs.to_dicts():
                wallet = row["wallet"]
                content += f"Wallet: {wallet}\n"
                content += "=" * 30 + "\n"

                # Create consolidated table with Yonas, Other, and Difference rows
                consolidated_data = pl.DataFrame(
                    {
                        "source": [
                            "Yonas",
                            other_name.title(),
                            f"Diff (Yonas-{other_name.title()})",
                        ],
                        "defi_allocation": [
                            (
                                Decimal(str(row["defi_wei"]))
                                / Decimal("1000000000000000000")
                            ),
                            (
                                Decimal(str(row[f"defi_wei_{other_name}"]))
                                / Decimal("1000000000000000000")
                            ),
                            (
                                Decimal(str(row["defi_wei_diff"]))
                                / Decimal("1000000000000000000")
                            ),
                        ],
                        "hwhype_allocation": [
                            (
                                Decimal(str(row["hwhype_wei"]))
                                / Decimal("1000000000000000000")
                            ),
                            (
                                Decimal(str(row[f"hwhype_wei_{other_name}"]))
                                / Decimal("1000000000000000000")
                            ),
                            (
                                Decimal(str(row["hwhype_wei_diff"]))
                                / Decimal("1000000000000000000")
                            ),
                        ],
                        "referral_allocation": [
                            (
                                Decimal(str(row["referral_wei"]))
                                / Decimal("1000000000000000000")
                            ),
                            (
                                Decimal(str(row[f"referral_wei_{other_name}"]))
                                / Decimal("1000000000000000000")
                            ),
                            (
                                Decimal(str(row["referral_wei_diff"]))
                                / Decimal("1000000000000000000")
                            ),
                        ],
                        "total_allocation": [
                            (
                                Decimal(str(row["total_wei"]))
                                / Decimal("1000000000000000000")
                            ),
                            (
                                Decimal(str(row[f"total_wei_{other_name}"]))
                                / Decimal("1000000000000000000")
                            ),
                            (
                                Decimal(str(row["total_wei_diff"]))
                                / Decimal("1000000000000000000")
                            ),
                        ],
                    }
                ).with_columns(
                    pl.col("defi_allocation").round(10).cast(pl.Decimal(None, 10)),
                    pl.col("hwhype_allocation").round(10).cast(pl.Decimal(None, 10)),
                    pl.col("referral_allocation").round(10).cast(pl.Decimal(None, 10)),
                    pl.col("total_allocation").round(10).cast(pl.Decimal(None, 10)),
                )

                content += f"{consolidated_data}\n"
                content += f"Total Difference: {row['total_wei_diff']} wei ({Decimal(str(row['total_wei_diff'])) / Decimal('1000000000000000000'):.6f} HWAVE)\n"
                content += "-" * 60 + "\n\n"

            self.log_to_file(f"major_diffs_yonas_vs_{other_name}.txt", content)

        # Calculate and log statistics
        stats = f"""DIFFERENCE STATISTICS: YONAS vs {other_name.upper()}
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

Common Wallets: {merged.height:,}

Difference Counts:
- Any DeFi difference:       {merged.filter(pl.col('defi_wei_diff') != 0).height:,}
- Any HWHYPE difference:     {merged.filter(pl.col('hwhype_wei_diff') != 0).height:,}
- Any Referral difference:   {merged.filter(pl.col('referral_wei_diff') != 0).height:,}
- Any Total difference:      {merged.filter(pl.col('total_wei_diff') != 0).height:,}
- Threshold+ differences:    {threshold_diffs.height:,}
- Major differences:         {major_diffs.height:,}

Aggregate Differences (wei):
- Total DeFi Diff:           {merged.select(pl.col('defi_wei_diff').sum()).item()}
- Total HWHYPE Diff:         {merged.select(pl.col('hwhype_wei_diff').sum()).item()}
- Total Referral Diff:       {merged.select(pl.col('referral_wei_diff').sum()).item()}
- Total Allocation Diff:     {merged.select(pl.col('total_wei_diff').sum()).item()}

Max Absolute Differences (wei):
- Max DeFi Diff:             {merged.select(pl.col('defi_wei_diff').abs().max()).item()}
- Max HWHYPE Diff:           {merged.select(pl.col('hwhype_wei_diff').abs().max()).item()}
- Max Referral Diff:         {merged.select(pl.col('referral_wei_diff').abs().max()).item()}
- Max Total Diff:            {merged.select(pl.col('total_wei_diff').abs().max()).item()}
"""
        self.log_to_file(f"stats_yonas_vs_{other_name}.txt", stats)
        print(f"\nYonas vs {other_name.title()}:")
        print(f"  Common wallets: {merged.height:,}")
        print(f"  Threshold differences: {threshold_diffs.height}")
        print(f"  Major differences: {major_diffs.height}")

    def test_wallet_details(
        self, yonas_df: pl.DataFrame, callan_df: pl.DataFrame, nam_df: pl.DataFrame
    ):
        """Test specific wallet details for debugging."""
        print(f"\n=== TEST WALLET DETAILS ({TEST_WALLET}) ===")

        datasets = [(yonas_df, "Yonas"), (callan_df, "Callan"), (nam_df, "Nam")]

        for df, name in datasets:
            wallet_data = df.filter(pl.col("wallet") == TEST_WALLET)
            if wallet_data.height > 0:
                # Convert wei to wave allocations for display (divide by 10^18)
                display_data = wallet_data.select(
                    pl.col("wallet"),
                    (
                        pl.col("defi_wei").cast(pl.Decimal(38, 0))
                        / pl.lit(Decimal("1000000000000000000"))
                    )
                    .round(10)
                    .cast(pl.Decimal(None, 10))
                    .alias("defi_allocation"),
                    (
                        pl.col("hwhype_wei").cast(pl.Decimal(38, 0))
                        / pl.lit(Decimal("1000000000000000000"))
                    )
                    .round(10)
                    .cast(pl.Decimal(None, 10))
                    .alias("hwhype_allocation"),
                    (
                        pl.col("referral_wei").cast(pl.Decimal(38, 0))
                        / pl.lit(Decimal("1000000000000000000"))
                    )
                    .round(10)
                    .cast(pl.Decimal(None, 10))
                    .alias("referral_allocation"),
                    (
                        pl.col("total_wei").cast(pl.Decimal(38, 0))
                        / pl.lit(Decimal("1000000000000000000"))
                    )
                    .round(10)
                    .cast(pl.Decimal(None, 10))
                    .alias("total_allocation"),
                )
                print(f"{name}: {display_data}")
            else:
                print(f"{name}: Wallet not found")

    def test_modified_comparison(self, yonas_df: pl.DataFrame):
        """Test comparison with artificially modified data to validate difference detection."""
        print(
            "Testing yonas data against modified version (should detect specific differences)..."
        )

        # Create a copy and modify one wallet's allocation
        yonas_modified = yonas_df.clone()

        # Find the first wallet with non-zero total allocation to modify
        test_wallet_row = yonas_modified.filter(pl.col("total_wei") > 0).head(1)

        if test_wallet_row.height == 0:
            self.log_error(
                "Modified-Comparison", "No wallets with allocations found for testing"
            )
            return

        test_wallet = test_wallet_row.select("wallet").item()
        original_total = test_wallet_row.select("total_wei").item()

        # Modify this wallet's allocation by adding 1000 HWAVE (1000 * 10^18 wei)
        modification_amount_wei = int(Decimal("1000") * Decimal("1000000000000000000"))
        modification_str = str(modification_amount_wei)
        new_total = int(original_total) + modification_amount_wei

        # Convert original values to strings for the calculation
        original_defi_str = str(int(test_wallet_row.select("defi_wei").item()))
        original_total_str = str(int(original_total))
        new_defi_str = str(int(original_defi_str) + modification_amount_wei)
        new_total_str = str(new_total)

        # Update the modified dataframe using string values
        yonas_modified = yonas_modified.with_columns(
            pl.when(pl.col("wallet") == test_wallet)
            .then(pl.lit(new_total_str).cast(pl.Decimal(38, 0)))
            .otherwise(pl.col("total_wei"))
            .alias("total_wei")
        )

        # Also modify the defi_wei to keep it consistent
        yonas_modified = yonas_modified.with_columns(
            pl.when(pl.col("wallet") == test_wallet)
            .then(pl.lit(new_defi_str).cast(pl.Decimal(38, 0)))
            .otherwise(pl.col("defi_wei"))
            .alias("defi_wei")
        )

        print(
            f"Modified wallet {test_wallet} by adding {modification_amount_wei} wei (+1000 HWAVE)"
        )
        print(f"Original total: {original_total} wei, New total: {new_total} wei")

        # Merge for comparison
        merged = yonas_df.join(
            yonas_modified, on="wallet", suffix="_modified", how="inner"
        )

        # Calculate differences - ensure both sides are same decimal type
        diff_columns = []
        columns_to_compare = ["defi_wei", "hwhype_wei", "referral_wei", "total_wei"]

        for col in columns_to_compare:
            diff_col = f"{col}_diff"
            # Cast both columns to ensure they're the same decimal type before subtraction
            merged = merged.with_columns(
                (
                    pl.col(col).cast(pl.Decimal(38, 0))
                    - pl.col(f"{col}_modified").cast(pl.Decimal(38, 0))
                ).alias(diff_col)
            )
            diff_columns.append(diff_col)

        # Check for differences
        total_differences = 0
        detected_test_wallet = False

        for diff_col in diff_columns:
            diffs = merged.filter(pl.col(diff_col) != 0)
            total_differences += diffs.height

            # Check if our test wallet difference was detected
            if diffs.filter(pl.col("wallet") == test_wallet).height > 0:
                detected_test_wallet = True

        # Verify we detected exactly the changes we made
        expected_diffs = 2  # defi_wei and total_wei should both show differences
        actual_diffs = total_differences

        if detected_test_wallet and actual_diffs == expected_diffs:
            self.log_pass(
                f"Modified-Comparison - Correctly detected {actual_diffs} differences for modified wallet"
            )
        elif detected_test_wallet:
            self.log_error(
                "Modified-Comparison",
                f"Detected test wallet changes but found {actual_diffs} total differences (expected {expected_diffs})",
            )
        else:
            self.log_error(
                "Modified-Comparison",
                f"Failed to detect changes to test wallet {test_wallet}",
            )

        # Verify wallet count consistency
        original_count = yonas_df.height
        merged_count = merged.height

        if original_count == merged_count:
            self.log_pass(
                f"Modified-Comparison Wallet Count - {original_count:,} wallets preserved"
            )
        else:
            self.log_error(
                "Modified-Comparison Wallet Count",
                f"Wallet count mismatch: {original_count} vs {merged_count}",
            )

        # Log the specific differences found for the test wallet
        test_wallet_diff = merged.filter(pl.col("wallet") == test_wallet)
        if test_wallet_diff.height > 0:
            row = test_wallet_diff.to_dicts()[0]
            print(f"Test wallet differences detected:")
            # Handle None values in the difference calculations
            for col in [
                "defi_wei_diff",
                "hwhype_wei_diff",
                "referral_wei_diff",
                "total_wei_diff",
            ]:
                diff_val = row[col]
                if diff_val is not None:
                    hwave_val = Decimal(str(diff_val)) / Decimal("1000000000000000000")
                    print(f"  {col}: {diff_val} wei ({hwave_val:.6f} HWAVE)")
                else:
                    print(f"  {col}: None wei (calculation error)")
        else:
            print("Test wallet not found in merged results")

    def run_all_tests(self):
        """Run all comparison tests."""
        print("WEI-BASED ALLOCATION COMPARISON SUITE")
        print("=" * 60)

        # Setup
        self.setup_output_dir()

        # Load data
        print("\n=== LOADING DATA ===")
        yonas_df = self.load_yonas_data()
        callan_df = self.load_callan_data()
        nam_df = self.load_nam_data()

        if yonas_df.height == 0:
            self.log_error("Main", "Failed to load reference data")
            return False

        # Test modified comparison (validation test)
        print("\n=== MODIFIED COMPARISON VALIDATION TEST ===")
        self.test_modified_comparison(yonas_df)

        # Test allocation sums for each dataset
        print("\n=== TESTING ALLOCATION SUMS ===")
        self.test_allocation_sums(yonas_df, "Yonas")
        if callan_df.height > 0:
            self.test_allocation_sums(callan_df, "Callan")
        if nam_df.height > 0:
            self.test_allocation_sums(nam_df, "Nam")

        # Test wallet details
        self.test_wallet_details(yonas_df, callan_df, nam_df)

        # Analyze overlaps
        if callan_df.height > 0 or nam_df.height > 0:
            self.analyze_wallet_overlap(yonas_df, callan_df, nam_df)

        # Compare allocations
        if callan_df.height > 0:
            self.compare_allocations(yonas_df, callan_df, "callan")
        if nam_df.height > 0:
            self.compare_allocations(yonas_df, nam_df, "nam")

        # Report results
        print("\n" + "=" * 60)
        if self.errors:
            print(f"❌ {len(self.errors)} test(s) failed:")
            for error in self.errors[-5:]:  # Show last 5 errors
                print(f"  {error}")
            if len(self.errors) > 5:
                print(f"  ... and {len(self.errors) - 5} more errors")
            print(f"\n✅ {len(self.passed_tests)} test(s) passed")
            print(f"\n📁 Check {self.output_dir} for detailed logs.")
            return False
        else:
            print(f"✅ All {len(self.passed_tests)} tests passed!")
            print(f"\n📁 Check {self.output_dir} for detailed logs.")
            return True


def main():
    """Main comparison runner."""
    comparison = AllocationComparison()
    success = comparison.run_all_tests()
    return 0 if success else 1


if __name__ == "__main__":
    import sys

    sys.exit(main())
