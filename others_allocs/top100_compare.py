#!/usr/bin/env python3
"""
Top 100 Referral Bonus Comparison Script

Compares top 100 referral bonus allocations between:
- Yonas data: output/8a_referral_bonus.csv (wallet_address, top100_referral_bonus_wave)
- Callan data: others_allocs/src/callan_top100.csv (address, cappedPoints)
- Nam data: others_allocs/src/nam_top_100.csv (address, points, allocation)

This script identifies missing addresses and compares allocation amounts across all three datasets.
"""

import polars as pl
from pathlib import Path
from datetime import datetime
import argparse

# Comparison thresholds
POINTS_THRESHOLD = 0.0000000  # Points difference threshold for significant differences
ALLOCATION_THRESHOLD = 1e18  # Wei threshold for significant differences (1 HWAVE)


class Top100Comparison:
    def __init__(self, comparison_mode="both"):
        self.output_dir = Path("logs/top100_comparison_logs")
        self.errors = []
        self.passed_tests = []
        self.comparison_mode = comparison_mode  # "points", "allocations", or "both"

    def setup_output_dir(self):
        """Setup output directory for logs."""
        self.output_dir.mkdir(parents=True, exist_ok=True)
        print(f"Output directory initialized: {self.output_dir}")

    def log_to_file(self, filename: str, content: str):
        """Log content to a file."""
        filepath = self.output_dir / filename
        with open(filepath, "w") as f:
            f.write(content)

    def log_error(self, test_name: str, message: str):
        """Log an error."""
        error_msg = f"❌ {test_name}: {message}"
        self.errors.append(error_msg)
        print(error_msg)

    def log_pass(self, message: str):
        """Log a passed test."""
        pass_msg = f"✅ {message}"
        self.passed_tests.append(pass_msg)
        print(pass_msg)

    def load_yonas_data(self):
        """Load Yonas top 100 referral bonus data."""
        try:
            df = pl.read_csv(
                "export/final_distributed_summary.csv", infer_schema_length=0
            )
            print(f"✅ Loaded Yonas data: {df.height:,} wallets")

            # Filter to only top 100 referral bonus addresses (non-zero top100_referral_bonus_wave)
            df = df.filter(
                pl.col("top100_referral_bonus_wave").cast(pl.Decimal(None, 6)) > 0
            )
            print(
                f"✅ Filtered to top 100 referral bonus addresses: {df.height:,} wallets"
            )

            # Standardize column names and ensure proper types
            df = df.select(
                [
                    pl.col("wallet_address").str.to_lowercase().alias("wallet"),
                    pl.col("top100_referral_bonus_wave")
                    .cast(pl.Decimal(None, 6))
                    .alias("yonas_points"),
                    pl.col("referral_bonus_hwave_wei")
                    .cast(pl.Decimal(None, 0))  # Use Decimal to handle large integers
                    .alias("yonas_allocation"),
                ]
            )

            return df
        except Exception as e:
            self.log_error("Load Yonas Data", f"Failed to load: {e}")
            return pl.DataFrame()

    def load_callan_data(self):
        """Load Callan top 100 referral bonus data."""
        try:
            # Read with schema overrides to handle large integers as strings
            df = pl.read_csv(
                "others_allocs/src/callan_top100.csv",
                schema_overrides={
                    "poolAllocation": pl.Decimal(None, 0),
                    "top100AllocationPoints": pl.Decimal(None, 6),
                    "address": pl.Utf8,
                },
            )
            print(f"✅ Loaded Callan data: {df.height:,} wallets")

            # Standardize column names and ensure proper types
            df = df.select(
                [
                    pl.col("address").str.to_lowercase().alias("wallet"),
                    pl.col("top100AllocationPoints")
                    .cast(pl.Decimal(None, 6))
                    .alias("callan_points"),
                    pl.lit(0)
                    # pl.col("poolAllocation")
                    .cast(pl.Decimal(None, 0))
                    .alias("callan_allocation"),
                ]
            )

            return df
        except Exception as e:
            self.log_error("Load Callan Data", f"Failed to load: {e}")
            return pl.DataFrame()

    def load_nam_data(self):
        """Load Nam top 100 referral bonus data."""
        try:
            # Read with schema overrides to handle large integers as strings
            df = pl.read_csv(
                "others_allocs/src/nam_top_100.csv",
                schema_overrides={
                    "referral_bonus_top100_allocation": pl.Utf8,  # Read as string to avoid overflow
                    "referral_bonus_top100_points": pl.Decimal(None, 6),
                    "address": pl.Utf8,
                },
            )
            print(f"✅ Loaded Nam data: {df.height:,} wallets")

            # Standardize column names and ensure proper types
            # Convert allocation from wei to HWAVE (divide by 10^18)
            df = df.select(
                [
                    pl.col("address").str.to_lowercase().alias("wallet"),
                    pl.col("referral_bonus_top100_points")
                    .cast(pl.Decimal(None, 6))
                    .alias("nam_points"),
                    (
                        pl.col("referral_bonus_top100_allocation").cast(
                            pl.Decimal(None, 0)
                        )
                    ).alias("nam_allocation"),
                ]
            )

            return df
        except Exception as e:
            self.log_error("Load Nam Data", f"Failed to load: {e}")
            return pl.DataFrame()

    def analyze_missing_addresses(
        self, yonas_df: pl.DataFrame, callan_df: pl.DataFrame, nam_df: pl.DataFrame
    ):
        """Analyze missing addresses between datasets."""
        print("\n=== MISSING ADDRESSES ANALYSIS ===")

        yonas_wallets = set(yonas_df.select("wallet").to_series().to_list())
        callan_wallets = set(callan_df.select("wallet").to_series().to_list())
        nam_wallets = set(nam_df.select("wallet").to_series().to_list())

        # Missing addresses analysis
        missing_in_callan = yonas_wallets - callan_wallets
        missing_in_yonas = callan_wallets - yonas_wallets
        missing_in_nam = yonas_wallets - nam_wallets
        missing_in_yonas_from_nam = nam_wallets - yonas_wallets
        common_wallets = yonas_wallets & callan_wallets & nam_wallets

        # Log missing in Callan with their allocations
        if missing_in_callan:
            missing_callan_data = yonas_df.filter(
                pl.col("wallet").is_in(list(missing_in_callan))
            ).sort("yonas_allocation", descending=True)

            content = (
                f"ADDRESSES MISSING IN CALLAN ({len(missing_in_callan)} addresses)\n"
            )
            content += "=" * 60 + "\n\n"

            total_missing_allocation = (
                missing_callan_data.select("yonas_allocation").sum().item()
            )
            content += f"Total allocation for missing addresses: {float(total_missing_allocation) / 1e18:,.2f} HWAVE\n\n"

            for row in missing_callan_data.to_dicts():
                content += f"Address: {row['wallet']}\n"
                content += f"  Yonas Allocation: {float(row['yonas_allocation']) / 1e18:,.2f} HWAVE\n\n"

            self.log_to_file("missing_in_callan.txt", content)

        # Log missing in Yonas with their allocations
        if missing_in_yonas:
            missing_yonas_data = callan_df.filter(
                pl.col("wallet").is_in(list(missing_in_yonas))
            ).sort("callan_allocation", descending=True)

            content = (
                f"ADDRESSES MISSING IN YONAS ({len(missing_in_yonas)} addresses)\n"
            )
            content += "=" * 60 + "\n\n"

            total_missing_allocation = (
                missing_yonas_data.select("callan_allocation").sum().item()
            )
            content += f"Total allocation for missing addresses: {float(total_missing_allocation) / 1e18:,.2f} HWAVE\n\n"

            for row in missing_yonas_data.to_dicts():
                content += f"Address: {row['wallet']}\n"
                content += f"  Callan Allocation: {float(row['callan_allocation']) / 1e18:,.2f} HWAVE\n\n"

            self.log_to_file("missing_in_yonas.txt", content)

        # Log missing in Nam with their allocations
        if missing_in_nam:
            missing_nam_data = yonas_df.filter(
                pl.col("wallet").is_in(list(missing_in_nam))
            ).sort("yonas_allocation", descending=True)

            content = f"ADDRESSES MISSING IN NAM ({len(missing_in_nam)} addresses)\n"
            content += "=" * 60 + "\n\n"

            total_missing_allocation = (
                missing_nam_data.select("yonas_allocation").sum().item()
            )
            total_missing_points = missing_nam_data.select("yonas_points").sum().item()
            content += f"Total allocation for missing addresses: {float(total_missing_allocation) / 1e18:,.2f} HWAVE\n"
            content += (
                f"Total points for missing addresses: {total_missing_points:,.2f}\n\n"
            )

            for row in missing_nam_data.to_dicts():
                content += f"Address: {row['wallet']}\n"
                content += f"  Yonas Points: {row['yonas_points']:,.2f}\n"
                content += f"  Yonas Allocation: {float(row['yonas_allocation']) / 1e18:,.2f} HWAVE\n\n"

            self.log_to_file("missing_in_nam.txt", content)

        # Log missing in Yonas from Nam with their allocations
        if missing_in_yonas_from_nam:
            missing_yonas_nam_data = nam_df.filter(
                pl.col("wallet").is_in(list(missing_in_yonas_from_nam))
            ).sort("nam_allocation", descending=True)

            content = f"ADDRESSES MISSING IN YONAS (from Nam) ({len(missing_in_yonas_from_nam)} addresses)\n"
            content += "=" * 60 + "\n\n"

            total_missing_allocation = (
                missing_yonas_nam_data.select("nam_allocation").sum().item()
            )
            total_missing_points = (
                missing_yonas_nam_data.select("nam_points").sum().item()
            )
            content += f"Total allocation for missing addresses: {float(total_missing_allocation) / 1e18:,.2f} HWAVE\n"
            content += (
                f"Total points for missing addresses: {total_missing_points:,.2f}\n\n"
            )

            for row in missing_yonas_nam_data.to_dicts():
                content += f"Address: {row['wallet']}\n"
                content += f"  Nam Points: {row['nam_points']:,.2f}\n"
                content += f"  Nam Allocation: {float(row['nam_allocation']) / 1e18:,.2f} HWAVE\n\n"

            self.log_to_file("missing_in_yonas_from_nam.txt", content)

        # Summary
        summary = f"""TOP 100 MISSING ADDRESSES SUMMARY
Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

Dataset Sizes:
- Yonas:              {len(yonas_wallets):,} addresses
- Callan:             {len(callan_wallets):,} addresses  
- Nam:                {len(nam_wallets):,} addresses

Missing Addresses:
- Missing in Callan:  {len(missing_in_callan):,} addresses
- Missing in Yonas:   {len(missing_in_yonas):,} addresses
- Missing in Nam:     {len(missing_in_nam):,} addresses
- Missing in Yonas (from Nam): {len(missing_in_yonas_from_nam):,} addresses

Common Addresses (all 3): {len(common_wallets):,} addresses
"""
        self.log_to_file("missing_addresses_summary.txt", summary)
        print(summary)

        return (
            len(missing_in_callan),
            len(missing_in_yonas),
            len(missing_in_nam),
            len(common_wallets),
        )

    def compare_yonas_vs_callan(self, yonas_df: pl.DataFrame, callan_df: pl.DataFrame):
        """Compare allocations between Yonas and Callan datasets."""
        print(f"\n=== YONAS vs CALLAN COMPARISON ({self.comparison_mode.upper()}) ===")

        # Merge datasets for comparison
        merged = yonas_df.join(callan_df, on="wallet", how="inner")

        if merged.height == 0:
            self.log_error("Compare Yonas vs Callan", "No common addresses found")
            return

        # Calculate differences based on comparison mode
        if self.comparison_mode in ["allocations", "both"]:
            merged = merged.with_columns(
                [
                    (pl.col("yonas_allocation") - pl.col("callan_allocation")).alias(
                        "allocation_diff"
                    ),
                    (pl.col("yonas_allocation") - pl.col("callan_allocation"))
                    .abs()
                    .alias("abs_allocation_diff"),
                ]
            )

        if self.comparison_mode in ["points", "both"]:
            merged = merged.with_columns(
                [
                    (pl.col("yonas_points") - pl.col("callan_points")).alias(
                        "points_diff"
                    ),
                    (pl.col("yonas_points") - pl.col("callan_points"))
                    .abs()
                    .alias("abs_points_diff"),
                ]
            )

        # Sort by the appropriate difference column
        if self.comparison_mode == "points":
            merged = merged.sort("abs_points_diff", descending=True)
            significant_diffs = merged.filter(
                pl.col("abs_points_diff") > POINTS_THRESHOLD
            )
        elif self.comparison_mode == "allocations":
            merged = merged.sort("abs_allocation_diff", descending=True)
            significant_diffs = merged.filter(
                pl.col("abs_allocation_diff")
                > pl.lit(ALLOCATION_THRESHOLD).cast(pl.Decimal(None, 0))
            )
        else:  # both
            merged = merged.sort("abs_allocation_diff", descending=True)
            significant_diffs = merged.filter(
                (pl.col("abs_allocation_diff") > ALLOCATION_THRESHOLD)
                | (pl.col("abs_points_diff") > POINTS_THRESHOLD)
            )

        # Create consolidated comparison table
        if significant_diffs.height > 0:
            threshold_text = ""
            if self.comparison_mode == "points":
                threshold_text = f"> {POINTS_THRESHOLD} points"
            elif self.comparison_mode == "allocations":
                threshold_text = f"> {ALLOCATION_THRESHOLD / 1e18:.0f} HWAVE"
            else:
                threshold_text = f"> {ALLOCATION_THRESHOLD / 1e18:.0f} HWAVE OR > {POINTS_THRESHOLD} points"

            content = f"SIGNIFICANT DIFFERENCES: YONAS vs CALLAN ({threshold_text})\n"
            content += f"Found: {significant_diffs.height} addresses\n"
            content += "=" * 80 + "\n\n"

            for row in significant_diffs.to_dicts():
                wallet = row["wallet"]
                content += f"Address: {wallet}\n"
                content += "=" * 40 + "\n"

                # Create consolidated table based on comparison mode
                if self.comparison_mode == "points":
                    consolidated_data = pl.DataFrame(
                        {
                            "source": ["Yonas", "Callan", "Diff (Yonas-Callan)"],
                            "points": [
                                row["yonas_points"],
                                row["callan_points"],
                                row["points_diff"],
                            ],
                        }
                    ).with_columns(pl.col("points").round(6))

                    content += f"{consolidated_data}\n"
                    content += (
                        f"Absolute Difference: {row['abs_points_diff']:,.6f} points\n"
                    )

                elif self.comparison_mode == "allocations":
                    consolidated_data = pl.DataFrame(
                        {
                            "source": ["Yonas", "Callan", "Diff (Yonas-Callan)"],
                            "allocation_wei": [
                                row["yonas_allocation"],
                                row["callan_allocation"],
                                row["allocation_diff"],
                            ],
                            "allocation_hwave": [
                                float(row["yonas_allocation"]) / 1e18,
                                float(row["callan_allocation"]) / 1e18,
                                float(row["allocation_diff"]) / 1e18,
                            ],
                        }
                    ).with_columns(pl.col("allocation_hwave").round(6))

                    content += f"{consolidated_data}\n"
                    content += f"Absolute Difference: {float(row['abs_allocation_diff']) / 1e18:,.6f} HWAVE\n"

                else:  # both
                    consolidated_data = pl.DataFrame(
                        {
                            "source": ["Yonas", "Callan", "Diff (Yonas-Callan)"],
                            "points": [
                                row["yonas_points"],
                                row["callan_points"],
                                row["points_diff"],
                            ],
                            "allocation_wei": [
                                row["yonas_allocation"],
                                row["callan_allocation"],
                                row["allocation_diff"],
                            ],
                            "allocation_hwave": [
                                float(row["yonas_allocation"]) / 1e18,
                                float(row["callan_allocation"]) / 1e18,
                                float(row["allocation_diff"]) / 1e18,
                            ],
                        }
                    ).with_columns(
                        pl.col("points").round(6), pl.col("allocation_hwave").round(6)
                    )

                    content += f"{consolidated_data}\n"
                    content += (
                        f"Absolute Points Difference: {row['abs_points_diff']:,.6f}\n"
                    )
                    content += f"Absolute Allocation Difference: {float(row['abs_allocation_diff']) / 1e18:,.6f} HWAVE\n"

                content += "-" * 80 + "\n\n"

            self.log_to_file(
                "significant_allocation_diffs_yonas_vs_callan.txt", content
            )

        # Statistics
        stats_content = f"""YONAS vs CALLAN COMPARISON STATISTICS ({self.comparison_mode.upper()})
Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

Common Addresses: {merged.height:,}
"""

        if self.comparison_mode in ["points", "both"]:
            total_yonas_points = merged.select("yonas_points").sum().item() or 0
            total_callan_points = merged.select("callan_points").sum().item() or 0
            total_points_diff = merged.select("points_diff").sum().item() or 0
            max_positive_points = merged.select("points_diff").max().item() or 0
            max_negative_points = merged.select("points_diff").min().item() or 0
            max_absolute_points = merged.select("abs_points_diff").max().item() or 0
            mean_points_diff = merged.select("points_diff").mean().item() or 0

            stats_content += f"""
Total Points:
- Yonas Total:        {total_yonas_points:,.2f}
- Callan Total:       {total_callan_points:,.2f}
- Points Difference:  {total_points_diff:,.2f}
"""

        if self.comparison_mode in ["allocations", "both"]:
            total_yonas = merged.select("yonas_allocation").sum().item()
            total_callan = merged.select("callan_allocation").sum().item()
            total_diff = merged.select("allocation_diff").sum().item()
            max_positive = merged.select("allocation_diff").max().item()
            max_negative = merged.select("allocation_diff").min().item()
            max_absolute = merged.select("abs_allocation_diff").max().item()
            mean_diff = merged.select("allocation_diff").mean().item()

            # Handle None values by converting to 0
            total_yonas = float(total_yonas or 0)
            total_callan = float(total_callan or 0)
            total_diff = float(total_diff or 0)
            max_positive = float(max_positive or 0)
            max_negative = float(max_negative or 0)
            max_absolute = float(max_absolute or 0)
            mean_diff = float(mean_diff or 0)

            stats_content += f"""
Total Allocations:
- Yonas Total:        {total_yonas / 1e18:,.2f} HWAVE
- Callan Total:       {total_callan / 1e18:,.2f} HWAVE
- Total Difference:   {total_diff / 1e18:,.2f} HWAVE
"""

        # Common difference statistics
        if self.comparison_mode == "points":
            diff_col = "points_diff"
        elif self.comparison_mode == "allocations":
            diff_col = "allocation_diff"
        else:  # both - use allocation_diff for main stats
            diff_col = "allocation_diff"

        stats_content += f"""
Difference Statistics:
- Addresses with differences:     {merged.filter(pl.col(diff_col) != 0).height:,}
- Addresses with exact match:     {merged.filter(pl.col(diff_col) == 0).height:,}
- Significant differences:        {significant_diffs.height:,}
"""

        if self.comparison_mode in ["points", "both"]:
            stats_content += f"""
Points Difference Range:
- Max Positive Points Diff:   {max_positive_points:,.2f}
- Max Negative Points Diff:   {max_negative_points:,.2f}
- Max Absolute Points Diff:   {max_absolute_points:,.2f}
- Mean Points Difference:     {mean_points_diff:,.2f}
"""

        if self.comparison_mode in ["allocations", "both"]:
            stats_content += f"""
Allocation Difference Range:
- Max Positive Alloc Diff:    {max_positive / 1e18:,.2f} HWAVE
- Max Negative Alloc Diff:    {max_negative / 1e18:,.2f} HWAVE
- Max Absolute Alloc Diff:    {max_absolute / 1e18:,.2f} HWAVE
- Mean Allocation Difference: {mean_diff / 1e18:,.2f} HWAVE
"""

        self.log_to_file(
            "allocation_comparison_stats_yonas_vs_callan.txt", stats_content
        )
        print(stats_content)

        return merged.height, significant_diffs.height

    def compare_yonas_vs_nam(self, yonas_df: pl.DataFrame, nam_df: pl.DataFrame):
        """Compare allocations between Yonas and Nam datasets."""
        print(f"\n=== YONAS vs NAM COMPARISON ({self.comparison_mode.upper()}) ===")

        # Merge datasets for comparison
        merged = yonas_df.join(nam_df, on="wallet", how="inner")

        if merged.height == 0:
            self.log_error("Compare Yonas vs Nam", "No common addresses found")
            return 0, 0

        # Calculate differences based on comparison mode
        if self.comparison_mode in ["points", "both"]:
            merged = merged.with_columns(
                [
                    (pl.col("yonas_points") - pl.col("nam_points")).alias(
                        "points_diff"
                    ),
                    (pl.col("yonas_points") - pl.col("nam_points"))
                    .abs()
                    .alias("abs_points_diff"),
                ]
            )

        if self.comparison_mode in ["allocations", "both"]:
            merged = merged.with_columns(
                [
                    (pl.col("yonas_allocation") - pl.col("nam_allocation")).alias(
                        "allocation_diff"
                    ),
                    (pl.col("yonas_allocation") - pl.col("nam_allocation"))
                    .abs()
                    .alias("abs_allocation_diff"),
                ]
            )

        # Sort by the appropriate difference column
        if self.comparison_mode == "points":
            merged = merged.sort("abs_points_diff", descending=True)
            significant_diffs = merged.filter(pl.col("abs_points_diff") > 1000)
        elif self.comparison_mode == "allocations":
            merged = merged.sort("abs_allocation_diff", descending=True)
            significant_diffs = merged.filter(pl.col("abs_allocation_diff") > 1e18)
        else:  # both
            merged = merged.sort("abs_allocation_diff", descending=True)
            significant_diffs = merged.filter(
                (pl.col("abs_allocation_diff") > 1e18)
                | (pl.col("abs_points_diff") > 1000)
            )

        # Create consolidated comparison table
        if significant_diffs.height > 0:
            threshold_text = ""
            if self.comparison_mode == "points":
                threshold_text = f"> {POINTS_THRESHOLD} points"
            elif self.comparison_mode == "allocations":
                threshold_text = f"> {ALLOCATION_THRESHOLD / 1e18:.0f} HWAVE"
            else:
                threshold_text = f"> {ALLOCATION_THRESHOLD / 1e18:.0f} HWAVE OR > {POINTS_THRESHOLD} points"

            content = f"SIGNIFICANT DIFFERENCES: YONAS vs NAM ({threshold_text})\n"
            content += f"Found: {significant_diffs.height} addresses\n"
            content += "=" * 80 + "\n\n"

            for row in significant_diffs.to_dicts():
                wallet = row["wallet"]
                content += f"Address: {wallet}\n"
                content += "=" * 40 + "\n"

                # Create consolidated table based on comparison mode
                if self.comparison_mode == "points":
                    consolidated_data = pl.DataFrame(
                        {
                            "source": ["Yonas", "Nam", "Diff (Yonas-Nam)"],
                            "points": [
                                row["yonas_points"],
                                row["nam_points"],
                                row["points_diff"],
                            ],
                        }
                    ).with_columns(pl.col("points").round(6))

                    content += f"{consolidated_data}\n"
                    content += (
                        f"Absolute Difference: {row['abs_points_diff']:,.6f} points\n"
                    )

                elif self.comparison_mode == "allocations":
                    consolidated_data = pl.DataFrame(
                        {
                            "source": ["Yonas", "Nam", "Diff (Yonas-Nam)"],
                            "allocation_wei": [
                                row["yonas_allocation"],
                                row["nam_allocation"],
                                row["allocation_diff"],
                            ],
                            "allocation_hwave": [
                                float(row["yonas_allocation"]) / 1e18,
                                float(row["nam_allocation"]) / 1e18,
                                float(row["allocation_diff"]) / 1e18,
                            ],
                        }
                    ).with_columns(pl.col("allocation_hwave").round(6))

                    content += f"{consolidated_data}\n"
                    content += f"Absolute Difference: {float(row['abs_allocation_diff']) / 1e18:,.6f} HWAVE\n"

                else:  # both
                    consolidated_data = pl.DataFrame(
                        {
                            "source": ["Yonas", "Nam", "Diff (Yonas-Nam)"],
                            "points": [
                                row["yonas_points"],
                                row["nam_points"],
                                row["points_diff"],
                            ],
                            "allocation_wei": [
                                row["yonas_allocation"],
                                row["nam_allocation"],
                                row["allocation_diff"],
                            ],
                            "allocation_hwave": [
                                float(row["yonas_allocation"]) / 1e18,
                                float(row["nam_allocation"]) / 1e18,
                                float(row["allocation_diff"]) / 1e18,
                            ],
                        }
                    ).with_columns(
                        pl.col("points").round(6), pl.col("allocation_hwave").round(6)
                    )

                    content += f"{consolidated_data}\n"
                    content += (
                        f"Absolute Points Difference: {row['abs_points_diff']:,.6f}\n"
                    )
                    content += f"Absolute Allocation Difference: {float(row['abs_allocation_diff']) / 1e18:,.6f} HWAVE\n"

                content += "-" * 80 + "\n\n"

            self.log_to_file("significant_allocation_diffs_yonas_vs_nam.txt", content)

        # Statistics
        stats_content = f"""YONAS vs NAM COMPARISON STATISTICS ({self.comparison_mode.upper()})
Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

Common Addresses: {merged.height:,}
"""

        # Points statistics (if applicable)
        if self.comparison_mode in ["points", "both"]:
            total_yonas_points = merged.select("yonas_points").sum().item() or 0
            total_nam_points = merged.select("nam_points").sum().item() or 0
            points_diff_total = merged.select("points_diff").sum().item() or 0
            max_positive_points = merged.select("points_diff").max().item() or 0
            max_negative_points = merged.select("points_diff").min().item() or 0
            mean_points_diff = merged.select("points_diff").mean().item() or 0

            stats_content += f"""
Total Points:
- Yonas Total:        {total_yonas_points:,.2f}
- Nam Total:          {total_nam_points:,.2f}
- Points Difference:  {points_diff_total:,.2f}
"""

        # Allocation statistics (if applicable)
        if self.comparison_mode in ["allocations", "both"]:
            total_yonas_alloc = merged.select("yonas_allocation").sum().item()
            total_nam_alloc = merged.select("nam_allocation").sum().item()
            total_alloc_diff = merged.select("allocation_diff").sum().item()
            max_positive_alloc = merged.select("allocation_diff").max().item()
            max_negative_alloc = merged.select("allocation_diff").min().item()
            max_absolute_alloc = merged.select("abs_allocation_diff").max().item()
            mean_alloc_diff = merged.select("allocation_diff").mean().item()

            # Handle None values for allocations
            total_yonas_alloc = float(total_yonas_alloc or 0)
            total_nam_alloc = float(total_nam_alloc or 0)
            total_alloc_diff = float(total_alloc_diff or 0)
            max_positive_alloc = float(max_positive_alloc or 0)
            max_negative_alloc = float(max_negative_alloc or 0)
            max_absolute_alloc = float(max_absolute_alloc or 0)
            mean_alloc_diff = float(mean_alloc_diff or 0)

            stats_content += f"""
Total Allocations:
- Yonas Total:        {total_yonas_alloc / 1e18:,.2f} HWAVE
- Nam Total:          {total_nam_alloc / 1e18:,.2f} HWAVE
- Total Difference:   {total_alloc_diff / 1e18:,.2f} HWAVE
"""

        # Difference statistics
        if self.comparison_mode == "points":
            diff_col = "points_diff"
        elif self.comparison_mode == "allocations":
            diff_col = "allocation_diff"
        else:  # both - use allocation_diff for main stats
            diff_col = "allocation_diff"

        stats_content += f"""
Difference Statistics:
- Addresses with differences:     {merged.filter(pl.col(diff_col) != 0).height:,}
- Addresses with exact match:     {merged.filter(pl.col(diff_col) == 0).height:,}
- Significant differences:        {significant_diffs.height:,}
"""

        if self.comparison_mode in ["points", "both"]:
            max_absolute_points = merged.select("abs_points_diff").max().item() or 0
            stats_content += f"""
Points Difference Range:
- Max Positive Points Diff:   {max_positive_points:,.2f}
- Max Negative Points Diff:   {max_negative_points:,.2f}
- Max Absolute Points Diff:   {max_absolute_points:,.2f}
- Mean Points Difference:     {mean_points_diff:,.2f}
"""

        if self.comparison_mode in ["allocations", "both"]:
            stats_content += f"""
Allocation Difference Range:
- Max Positive Alloc Diff:    {max_positive_alloc / 1e18:,.2f} HWAVE
- Max Negative Alloc Diff:    {max_negative_alloc / 1e18:,.2f} HWAVE
- Max Absolute Alloc Diff:    {max_absolute_alloc / 1e18:,.2f} HWAVE
- Mean Allocation Difference: {mean_alloc_diff / 1e18:,.2f} HWAVE
"""

        self.log_to_file("allocation_comparison_stats_yonas_vs_nam.txt", stats_content)
        print(stats_content)

        return merged.height, significant_diffs.height

    def compare_callan_vs_nam(self, callan_df: pl.DataFrame, nam_df: pl.DataFrame):
        """Compare allocations between Callan and Nam datasets."""
        print(f"\n=== CALLAN vs NAM COMPARISON ({self.comparison_mode.upper()}) ===")

        # Merge datasets for comparison
        merged = callan_df.join(nam_df, on="wallet", how="inner")

        if merged.height == 0:
            self.log_error("Compare Callan vs Nam", "No common addresses found")
            return 0, 0

        # Calculate differences based on comparison mode
        if self.comparison_mode in ["points", "both"]:
            merged = merged.with_columns(
                [
                    (pl.col("callan_points") - pl.col("nam_points")).alias(
                        "points_diff"
                    ),
                    (pl.col("callan_points") - pl.col("nam_points"))
                    .abs()
                    .alias("abs_points_diff"),
                ]
            )

        if self.comparison_mode in ["allocations", "both"]:
            merged = merged.with_columns(
                [
                    (pl.col("callan_allocation") - pl.col("nam_allocation")).alias(
                        "allocation_diff"
                    ),
                    (pl.col("callan_allocation") - pl.col("nam_allocation"))
                    .abs()
                    .alias("abs_allocation_diff"),
                ]
            )

        # Sort by the appropriate difference column
        if self.comparison_mode == "points":
            merged = merged.sort("abs_points_diff", descending=True)
            significant_diffs = merged.filter(pl.col("abs_points_diff") > 1000)
        elif self.comparison_mode == "allocations":
            merged = merged.sort("abs_allocation_diff", descending=True)
            significant_diffs = merged.filter(pl.col("abs_allocation_diff") > 1e18)
        else:  # both
            merged = merged.sort("abs_allocation_diff", descending=True)
            significant_diffs = merged.filter(
                (pl.col("abs_allocation_diff") > 1e18)
                | (pl.col("abs_points_diff") > 1000)
            )

        # Create consolidated comparison table
        if significant_diffs.height > 0:
            threshold_text = ""
            if self.comparison_mode == "points":
                threshold_text = f"> {POINTS_THRESHOLD} points"
            elif self.comparison_mode == "allocations":
                threshold_text = f"> {ALLOCATION_THRESHOLD / 1e18:.0f} HWAVE"
            else:
                threshold_text = f"> {ALLOCATION_THRESHOLD / 1e18:.0f} HWAVE OR > {POINTS_THRESHOLD} points"

            content = f"SIGNIFICANT DIFFERENCES: CALLAN vs NAM ({threshold_text})\n"
            content += f"Found: {significant_diffs.height} addresses\n"
            content += "=" * 80 + "\n\n"

            for row in significant_diffs.to_dicts():
                wallet = row["wallet"]
                content += f"Address: {wallet}\n"
                content += "=" * 40 + "\n"

                # Create consolidated table based on comparison mode
                if self.comparison_mode == "points":
                    consolidated_data = pl.DataFrame(
                        {
                            "source": ["Callan", "Nam", "Diff (Callan-Nam)"],
                            "points": [
                                row["callan_points"],
                                row["nam_points"],
                                row["points_diff"],
                            ],
                        }
                    ).with_columns(pl.col("points").round(6))

                    content += f"{consolidated_data}\n"
                    content += (
                        f"Absolute Difference: {row['abs_points_diff']:,.6f} points\n"
                    )

                elif self.comparison_mode == "allocations":
                    consolidated_data = pl.DataFrame(
                        {
                            "source": ["Callan", "Nam", "Diff (Callan-Nam)"],
                            "allocation_wei": [
                                row["callan_allocation"],
                                row["nam_allocation"],
                                row["allocation_diff"],
                            ],
                            "allocation_hwave": [
                                float(row["callan_allocation"]) / 1e18,
                                float(row["nam_allocation"]) / 1e18,
                                float(row["allocation_diff"]) / 1e18,
                            ],
                        }
                    ).with_columns(pl.col("allocation_hwave").round(6))

                    content += f"{consolidated_data}\n"
                    content += f"Absolute Difference: {float(row['abs_allocation_diff']) / 1e18:,.6f} HWAVE\n"

                else:  # both
                    consolidated_data = pl.DataFrame(
                        {
                            "source": ["Callan", "Nam", "Diff (Callan-Nam)"],
                            "points": [
                                row["callan_points"],
                                row["nam_points"],
                                row["points_diff"],
                            ],
                            "allocation_wei": [
                                row["callan_allocation"],
                                row["nam_allocation"],
                                row["allocation_diff"],
                            ],
                            "allocation_hwave": [
                                float(row["callan_allocation"]) / 1e18,
                                float(row["nam_allocation"]) / 1e18,
                                float(row["allocation_diff"]) / 1e18,
                            ],
                        }
                    ).with_columns(
                        pl.col("points").round(6), pl.col("allocation_hwave").round(6)
                    )

                    content += f"{consolidated_data}\n"
                    content += (
                        f"Absolute Points Difference: {row['abs_points_diff']:,.6f}\n"
                    )
                    content += f"Absolute Allocation Difference: {float(row['abs_allocation_diff']) / 1e18:,.6f} HWAVE\n"

                content += "-" * 80 + "\n\n"

            self.log_to_file("significant_allocation_diffs_callan_vs_nam.txt", content)

        # Statistics
        stats_content = f"""CALLAN vs NAM COMPARISON STATISTICS ({self.comparison_mode.upper()})
Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

Common Addresses: {merged.height:,}
"""

        # Points statistics (if applicable)
        if self.comparison_mode in ["points", "both"]:
            total_callan_points = merged.select("callan_points").sum().item() or 0
            total_nam_points = merged.select("nam_points").sum().item() or 0
            points_diff_total = merged.select("points_diff").sum().item() or 0
            max_positive_points = merged.select("points_diff").max().item() or 0
            max_negative_points = merged.select("points_diff").min().item() or 0
            mean_points_diff = merged.select("points_diff").mean().item() or 0

            stats_content += f"""
Total Points:
- Callan Total:       {total_callan_points:,.2f}
- Nam Total:          {total_nam_points:,.2f}
- Points Difference:  {points_diff_total:,.2f}
"""

        # Allocation statistics (if applicable)
        if self.comparison_mode in ["allocations", "both"]:
            total_callan_alloc = merged.select("callan_allocation").sum().item()
            total_nam_alloc = merged.select("nam_allocation").sum().item()
            total_alloc_diff = merged.select("allocation_diff").sum().item()
            max_positive_alloc = merged.select("allocation_diff").max().item()
            max_negative_alloc = merged.select("allocation_diff").min().item()
            max_absolute_alloc = merged.select("abs_allocation_diff").max().item()
            mean_alloc_diff = merged.select("allocation_diff").mean().item()

            # Handle None values for allocations
            total_callan_alloc = float(total_callan_alloc or 0)
            total_nam_alloc = float(total_nam_alloc or 0)
            total_alloc_diff = float(total_alloc_diff or 0)
            max_positive_alloc = float(max_positive_alloc or 0)
            max_negative_alloc = float(max_negative_alloc or 0)
            max_absolute_alloc = float(max_absolute_alloc or 0)
            mean_alloc_diff = float(mean_alloc_diff or 0)

            stats_content += f"""
Total Allocations:
- Callan Total:       {total_callan_alloc / 1e18:,.2f} HWAVE
- Nam Total:          {total_nam_alloc / 1e18:,.2f} HWAVE
- Total Difference:   {total_alloc_diff / 1e18:,.2f} HWAVE
"""

        # Difference statistics
        if self.comparison_mode == "points":
            diff_col = "points_diff"
        elif self.comparison_mode == "allocations":
            diff_col = "allocation_diff"
        else:  # both - use allocation_diff for main stats
            diff_col = "allocation_diff"

        stats_content += f"""
Difference Statistics:
- Addresses with differences:     {merged.filter(pl.col(diff_col) != 0).height:,}
- Addresses with exact match:     {merged.filter(pl.col(diff_col) == 0).height:,}
- Significant differences:        {significant_diffs.height:,}
"""

        if self.comparison_mode in ["points", "both"]:
            max_absolute_points = merged.select("abs_points_diff").max().item() or 0
            stats_content += f"""
Points Difference Range:
- Max Positive Points Diff:   {max_positive_points:,.2f}
- Max Negative Points Diff:   {max_negative_points:,.2f}
- Max Absolute Points Diff:   {max_absolute_points:,.2f}
- Mean Points Difference:     {mean_points_diff:,.2f}
"""

        if self.comparison_mode in ["allocations", "both"]:
            stats_content += f"""
Allocation Difference Range:
- Max Positive Alloc Diff:    {max_positive_alloc / 1e18:,.2f} HWAVE
- Max Negative Alloc Diff:    {max_negative_alloc / 1e18:,.2f} HWAVE
- Max Absolute Alloc Diff:    {max_absolute_alloc / 1e18:,.2f} HWAVE
- Mean Allocation Difference: {mean_alloc_diff / 1e18:,.2f} HWAVE
"""

        self.log_to_file("allocation_comparison_stats_callan_vs_nam.txt", stats_content)
        print(stats_content)

        return merged.height, significant_diffs.height

    def run_comparison(self):
        """Run the complete top 100 comparison."""
        print(
            f"TOP 100 REFERRAL BONUS COMPARISON (3-WAY) - MODE: {self.comparison_mode.upper()}"
        )
        print("=" * 70)

        # Setup
        self.setup_output_dir()

        # Load data
        print("\n=== LOADING DATA ===")
        yonas_df = self.load_yonas_data()
        callan_df = self.load_callan_data()
        nam_df = self.load_nam_data()

        if yonas_df.height == 0:
            self.log_error("Main", "Failed to load Yonas data")
            return False

        # Analyze missing addresses
        missing_callan, missing_yonas, missing_nam, common = (
            self.analyze_missing_addresses(yonas_df, callan_df, nam_df)
        )

        # Compare allocations between all pairs
        yonas_callan_common, yonas_callan_diffs = self.compare_yonas_vs_callan(
            yonas_df, callan_df
        )

        if nam_df.height > 0:
            yonas_nam_common, yonas_nam_diffs = self.compare_yonas_vs_nam(
                yonas_df, nam_df
            )

            if callan_df.height > 0:
                callan_nam_common, callan_nam_diffs = self.compare_callan_vs_nam(
                    callan_df, nam_df
                )
            else:
                callan_nam_common, callan_nam_diffs = 0, 0
        else:
            yonas_nam_common, yonas_nam_diffs = 0, 0
            callan_nam_common, callan_nam_diffs = 0, 0

        # Report results
        print("\n" + "=" * 60)
        print("3-WAY COMPARISON SUMMARY:")
        print(f"  Missing in Callan: {missing_callan}")
        print(f"  Missing in Yonas: {missing_yonas}")
        print(f"  Missing in Nam: {missing_nam}")
        print(f"  Common addresses (all 3): {common}")
        print("\nPairwise Comparisons:")
        print(
            f"  Yonas vs Callan - Common: {yonas_callan_common}, Significant diffs: {yonas_callan_diffs}"
        )
        print(
            f"  Yonas vs Nam - Common: {yonas_nam_common}, Significant diffs: {yonas_nam_diffs}"
        )
        print(
            f"  Callan vs Nam - Common: {callan_nam_common}, Significant diffs: {callan_nam_diffs}"
        )

        if self.errors:
            print(f"\n❌ {len(self.errors)} error(s) occurred:")
            for error in self.errors:
                print(f"   {error}")
        else:
            print("\n✅ 3-way comparison completed successfully!")

        print(f"\n📁 Check {self.output_dir} for detailed logs.")
        return len(self.errors) == 0


def main():
    """Main comparison runner with command line arguments."""
    parser = argparse.ArgumentParser(
        description="Compare top 100 referral bonus data between Yonas, Callan, and Nam datasets"
    )
    parser.add_argument(
        "--mode",
        choices=["points", "allocations", "both"],
        default="both",
        help="Comparison mode: 'points' for points only, 'allocations' for allocations only, 'both' for both (default: both)",
    )

    args = parser.parse_args()

    print(f"Running comparison in '{args.mode}' mode...")
    comparison = Top100Comparison(comparison_mode=args.mode)
    success = comparison.run_comparison()
    return 0 if success else 1


if __name__ == "__main__":
    import sys

    sys.exit(main())
