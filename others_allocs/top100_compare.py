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


class Top100Comparison:
    def __init__(self):
        self.output_dir = Path("logs/top100_comparison_logs")
        self.errors = []
        self.passed_tests = []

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
            df = pl.read_csv("output/8b_referral_bonus.csv")
            print(f"✅ Loaded Yonas data: {df.height:,} wallets")

            # Standardize column names and ensure proper types
            df = df.select(
                [
                    pl.col("wallet_address").str.to_lowercase().alias("wallet"),
                    pl.col("top100_referral_bonus_wave")
                    .cast(pl.Float64)
                    .alias("yonas_points"),
                    pl.col("top100_referral_bonus_wave")
                    .cast(pl.Float64)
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
                    "poolAllocation": pl.Utf8,  # Read as string to avoid overflow
                    "cappedPoints": pl.Float64,
                    "address": pl.Utf8,
                },
            )
            print(f"✅ Loaded Callan data: {df.height:,} wallets")

            # Standardize column names and ensure proper types
            df = df.select(
                [
                    pl.col("address").str.to_lowercase().alias("wallet"),
                    pl.col("cappedPoints").cast(pl.Float64).alias("callan_points"),
                    pl.col("cappedPoints").cast(pl.Float64).alias("callan_allocation"),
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
                    "allocation": pl.Utf8,  # Read as string to avoid overflow
                    "points": pl.Float64,
                    "address": pl.Utf8
                }
            )
            print(f"✅ Loaded Nam data: {df.height:,} wallets")
            
            # Standardize column names and ensure proper types
            # Convert allocation from wei to HWAVE (divide by 10^18)
            df = df.select([
                pl.col("address").str.to_lowercase().alias("wallet"),
                pl.col("points").cast(pl.Float64).alias("nam_points"),
                (pl.col("allocation").cast(pl.Float64) / 1e18).alias("nam_allocation")
            ])
            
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
            content += f"Total allocation for missing addresses: {total_missing_allocation:,.2f} HWAVE\n\n"

            for row in missing_callan_data.to_dicts():
                content += f"Address: {row['wallet']}\n"
                content += (
                    f"  Yonas Allocation: {row['yonas_allocation']:,.2f} HWAVE\n\n"
                )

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
            content += f"Total allocation for missing addresses: {total_missing_allocation:,.2f} HWAVE\n\n"

            for row in missing_yonas_data.to_dicts():
                content += f"Address: {row['wallet']}\n"
                content += (
                    f"  Callan Allocation: {row['callan_allocation']:,.2f} HWAVE\n\n"
                )

            self.log_to_file("missing_in_yonas.txt", content)

        # Log missing in Nam with their allocations
        if missing_in_nam:
            missing_nam_data = yonas_df.filter(
                pl.col("wallet").is_in(list(missing_in_nam))
            ).sort("yonas_allocation", descending=True)
            
            content = f"ADDRESSES MISSING IN NAM ({len(missing_in_nam)} addresses)\n"
            content += "=" * 60 + "\n\n"
            
            total_missing_allocation = missing_nam_data.select("yonas_allocation").sum().item()
            total_missing_points = missing_nam_data.select("yonas_points").sum().item()
            content += f"Total allocation for missing addresses: {total_missing_allocation:,.2f} HWAVE\n"
            content += f"Total points for missing addresses: {total_missing_points:,.2f}\n\n"
            
            for row in missing_nam_data.to_dicts():
                content += f"Address: {row['wallet']}\n"
                content += f"  Yonas Points: {row['yonas_points']:,.2f}\n"
                content += f"  Yonas Allocation: {row['yonas_allocation']:,.2f} HWAVE\n\n"
            
            self.log_to_file("missing_in_nam.txt", content)

        # Log missing in Yonas from Nam with their allocations
        if missing_in_yonas_from_nam:
            missing_yonas_nam_data = nam_df.filter(
                pl.col("wallet").is_in(list(missing_in_yonas_from_nam))
            ).sort("nam_allocation", descending=True)
            
            content = f"ADDRESSES MISSING IN YONAS (from Nam) ({len(missing_in_yonas_from_nam)} addresses)\n"
            content += "=" * 60 + "\n\n"
            
            total_missing_allocation = missing_yonas_nam_data.select("nam_allocation").sum().item()
            total_missing_points = missing_yonas_nam_data.select("nam_points").sum().item()
            content += f"Total allocation for missing addresses: {total_missing_allocation:,.2f} HWAVE\n"
            content += f"Total points for missing addresses: {total_missing_points:,.2f}\n\n"
            
            for row in missing_yonas_nam_data.to_dicts():
                content += f"Address: {row['wallet']}\n"
                content += f"  Nam Points: {row['nam_points']:,.2f}\n"
                content += f"  Nam Allocation: {row['nam_allocation']:,.2f} HWAVE\n\n"
            
            self.log_to_file("missing_in_yonas_from_nam.txt", content)

        # Summary
        summary = f"""TOP 100 MISSING ADDRESSES SUMMARY
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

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

        return len(missing_in_callan), len(missing_in_yonas), len(missing_in_nam), len(common_wallets)

    def compare_allocations(self, yonas_df: pl.DataFrame, callan_df: pl.DataFrame):
        """Compare allocations for common addresses."""
        print("\n=== ALLOCATION COMPARISON ===")

        # Merge datasets for comparison
        merged = yonas_df.join(callan_df, on="wallet", how="inner")

        if merged.height == 0:
            self.log_error("Compare Allocations", "No common addresses found")
            return

        # Calculate differences
        merged = merged.with_columns(
            [
                (pl.col("yonas_allocation") - pl.col("callan_allocation")).alias(
                    "allocation_diff"
                ),
                (pl.col("yonas_allocation") - pl.col("callan_allocation"))
                .abs()
                .alias("abs_diff"),
            ]
        )

        # Sort by absolute difference descending
        merged = merged.sort("abs_diff", descending=True)

        # Find significant differences (> 1000 HWAVE)
        significant_diffs = merged.filter(pl.col("abs_diff") > 1000)

        # Create consolidated comparison table
        if significant_diffs.height > 0:
            content = f"SIGNIFICANT ALLOCATION DIFFERENCES (> 1000 HWAVE)\n"
            content += f"Found: {significant_diffs.height} addresses\n"
            content += "=" * 80 + "\n\n"

            for row in significant_diffs.to_dicts():
                wallet = row["wallet"]
                content += f"Address: {wallet}\n"
                content += "=" * 40 + "\n"

                # Create consolidated table with Yonas, Callan, and Difference rows
                consolidated_data = pl.DataFrame(
                    {
                        "source": ["Yonas", "Callan", "Diff (Yonas-Callan)"],
                        "allocation": [
                            row["yonas_allocation"],
                            row["callan_allocation"],
                            row["allocation_diff"],
                        ],
                    }
                ).with_columns(pl.col("allocation").round(6))

                content += f"{consolidated_data}\n"
                content += f"Absolute Difference: {row['abs_diff']:,.6f} HWAVE\n"
                content += "-" * 80 + "\n\n"

            self.log_to_file("significant_allocation_diffs.txt", content)

        # Statistics
        stats = f"""ALLOCATION COMPARISON STATISTICS
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

Common Addresses: {merged.height:,}

Total Allocations:
- Yonas Total:        {merged.select("yonas_allocation").sum().item():,.2f} HWAVE
- Callan Total:       {merged.select("callan_allocation").sum().item():,.2f} HWAVE
- Total Difference:   {merged.select("allocation_diff").sum().item():,.2f} HWAVE

Difference Statistics:
- Addresses with differences:     {merged.filter(pl.col("allocation_diff") != 0).height:,}
- Addresses with exact match:     {merged.filter(pl.col("allocation_diff") == 0).height:,}
- Significant differences (>1K):  {significant_diffs.height:,}

Difference Range:
- Max Positive Diff:  {merged.select("allocation_diff").max().item():,.2f} HWAVE
- Max Negative Diff:  {merged.select("allocation_diff").min().item():,.2f} HWAVE
- Max Absolute Diff:  {merged.select("abs_diff").max().item():,.2f} HWAVE
- Mean Difference:    {merged.select("allocation_diff").mean().item():,.2f} HWAVE
"""
        self.log_to_file("allocation_comparison_stats.txt", stats)
        print(stats)

        return merged.height, significant_diffs.height

    def compare_yonas_vs_nam(self, yonas_df: pl.DataFrame, nam_df: pl.DataFrame):
        """Compare allocations between Yonas and Nam datasets."""
        print("\n=== YONAS vs NAM COMPARISON ===")

        # Merge datasets for comparison
        merged = yonas_df.join(nam_df, on="wallet", how="inner")
        
        if merged.height == 0:
            self.log_error("Compare Yonas vs Nam", "No common addresses found")
            return 0, 0

        # Calculate differences
        merged = merged.with_columns([
            (pl.col("yonas_points") - pl.col("nam_points")).alias("points_diff"),
            (pl.col("yonas_allocation") - pl.col("nam_allocation")).alias("allocation_diff"),
            (pl.col("yonas_allocation") - pl.col("nam_allocation")).abs().alias("abs_diff")
        ])

        # Sort by absolute difference descending
        merged = merged.sort("abs_diff", descending=True)

        # Find significant differences (> 1000 HWAVE)
        significant_diffs = merged.filter(pl.col("abs_diff") > 1000)
        
        # Create consolidated comparison table
        if significant_diffs.height > 0:
            content = f"SIGNIFICANT ALLOCATION DIFFERENCES: YONAS vs NAM (> 1000 HWAVE)\n"
            content += f"Found: {significant_diffs.height} addresses\n"
            content += "=" * 80 + "\n\n"

            for row in significant_diffs.to_dicts():
                wallet = row['wallet']
                content += f"Address: {wallet}\n"
                content += "=" * 40 + "\n"
                
                # Create consolidated table with Yonas, Nam, and Difference rows
                consolidated_data = pl.DataFrame({
                    "source": ["Yonas", "Nam", "Diff (Yonas-Nam)"],
                    "points": [
                        row['yonas_points'],
                        row['nam_points'],
                        row['points_diff']
                    ],
                    "allocation": [
                        row['yonas_allocation'],
                        row['nam_allocation'],
                        row['allocation_diff']
                    ]
                }).with_columns(
                    pl.col("points").round(6),
                    pl.col("allocation").round(6)
                )
                
                content += f"{consolidated_data}\n"
                content += f"Absolute Difference: {row['abs_diff']:,.6f} HWAVE\n"
                content += "-" * 80 + "\n\n"

            self.log_to_file("significant_allocation_diffs_yonas_vs_nam.txt", content)

        # Statistics
        stats = f"""YONAS vs NAM COMPARISON STATISTICS
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

Common Addresses: {merged.height:,}

Total Points:
- Yonas Total:        {merged.select("yonas_points").sum().item():,.2f}
- Nam Total:          {merged.select("nam_points").sum().item():,.2f}
- Points Difference:  {merged.select("points_diff").sum().item():,.2f}

Total Allocations:
- Yonas Total:        {merged.select("yonas_allocation").sum().item():,.2f} HWAVE
- Nam Total:          {merged.select("nam_allocation").sum().item():,.2f} HWAVE
- Total Difference:   {merged.select("allocation_diff").sum().item():,.2f} HWAVE

Difference Statistics:
- Addresses with differences:     {merged.filter(pl.col("allocation_diff") != 0).height:,}
- Addresses with exact match:     {merged.filter(pl.col("allocation_diff") == 0).height:,}
- Significant differences (>1K):  {significant_diffs.height:,}

Difference Range:
- Max Positive Points Diff:   {merged.select("points_diff").max().item():,.2f}
- Max Negative Points Diff:   {merged.select("points_diff").min().item():,.2f}
- Max Positive Alloc Diff:    {merged.select("allocation_diff").max().item():,.2f} HWAVE
- Max Negative Alloc Diff:    {merged.select("allocation_diff").min().item():,.2f} HWAVE
- Max Absolute Diff:          {merged.select("abs_diff").max().item():,.2f} HWAVE
- Mean Points Difference:     {merged.select("points_diff").mean().item():,.2f}
- Mean Allocation Difference: {merged.select("allocation_diff").mean().item():,.2f} HWAVE
"""
        self.log_to_file("allocation_comparison_stats_yonas_vs_nam.txt", stats)
        print(stats)

        return merged.height, significant_diffs.height

    def compare_callan_vs_nam(self, callan_df: pl.DataFrame, nam_df: pl.DataFrame):
        """Compare allocations between Callan and Nam datasets."""
        print("\n=== CALLAN vs NAM COMPARISON ===")

        # Merge datasets for comparison
        merged = callan_df.join(nam_df, on="wallet", how="inner")
        
        if merged.height == 0:
            self.log_error("Compare Callan vs Nam", "No common addresses found")
            return 0, 0

        # Calculate differences
        merged = merged.with_columns([
            (pl.col("callan_points") - pl.col("nam_points")).alias("points_diff"),
            (pl.col("callan_allocation") - pl.col("nam_allocation")).alias("allocation_diff"),
            (pl.col("callan_allocation") - pl.col("nam_allocation")).abs().alias("abs_diff")
        ])

        # Sort by absolute difference descending
        merged = merged.sort("abs_diff", descending=True)

        # Find significant differences (> 1000 HWAVE)
        significant_diffs = merged.filter(pl.col("abs_diff") > 1000)
        
        # Create consolidated comparison table
        if significant_diffs.height > 0:
            content = f"SIGNIFICANT ALLOCATION DIFFERENCES: CALLAN vs NAM (> 1000 HWAVE)\n"
            content += f"Found: {significant_diffs.height} addresses\n"
            content += "=" * 80 + "\n\n"

            for row in significant_diffs.to_dicts():
                wallet = row['wallet']
                content += f"Address: {wallet}\n"
                content += "=" * 40 + "\n"
                
                # Create consolidated table with Callan, Nam, and Difference rows
                consolidated_data = pl.DataFrame({
                    "source": ["Callan", "Nam", "Diff (Callan-Nam)"],
                    "points": [
                        row['callan_points'],
                        row['nam_points'],
                        row['points_diff']
                    ],
                    "allocation": [
                        row['callan_allocation'],
                        row['nam_allocation'],
                        row['allocation_diff']
                    ]
                }).with_columns(
                    pl.col("points").round(6),
                    pl.col("allocation").round(6)
                )
                
                content += f"{consolidated_data}\n"
                content += f"Absolute Difference: {row['abs_diff']:,.6f} HWAVE\n"
                content += "-" * 80 + "\n\n"

            self.log_to_file("significant_allocation_diffs_callan_vs_nam.txt", content)

        # Statistics
        stats = f"""CALLAN vs NAM COMPARISON STATISTICS
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

Common Addresses: {merged.height:,}

Total Points:
- Callan Total:       {merged.select("callan_points").sum().item():,.2f}
- Nam Total:          {merged.select("nam_points").sum().item():,.2f}
- Points Difference:  {merged.select("points_diff").sum().item():,.2f}

Total Allocations:
- Callan Total:       {merged.select("callan_allocation").sum().item():,.2f} HWAVE
- Nam Total:          {merged.select("nam_allocation").sum().item():,.2f} HWAVE
- Total Difference:   {merged.select("allocation_diff").sum().item():,.2f} HWAVE

Difference Statistics:
- Addresses with differences:     {merged.filter(pl.col("allocation_diff") != 0).height:,}
- Addresses with exact match:     {merged.filter(pl.col("allocation_diff") == 0).height:,}
- Significant differences (>1K):  {significant_diffs.height:,}

Difference Range:
- Max Positive Points Diff:   {merged.select("points_diff").max().item():,.2f}
- Max Negative Points Diff:   {merged.select("points_diff").min().item():,.2f}
- Max Positive Alloc Diff:    {merged.select("allocation_diff").max().item():,.2f} HWAVE
- Max Negative Alloc Diff:    {merged.select("allocation_diff").min().item():,.2f} HWAVE
- Max Absolute Diff:          {merged.select("abs_diff").max().item():,.2f} HWAVE
- Mean Points Difference:     {merged.select("points_diff").mean().item():,.2f}
- Mean Allocation Difference: {merged.select("allocation_diff").mean().item():,.2f} HWAVE
"""
        self.log_to_file("allocation_comparison_stats_callan_vs_nam.txt", stats)
        print(stats)

        return merged.height, significant_diffs.height

    def run_comparison(self):
        """Run the complete top 100 comparison."""
        print("TOP 100 REFERRAL BONUS COMPARISON (3-WAY)")
        print("=" * 60)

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
        missing_callan, missing_yonas, missing_nam, common = self.analyze_missing_addresses(
            yonas_df, callan_df, nam_df
        )

        # Compare allocations between all pairs
        yonas_callan_common, yonas_callan_diffs = self.compare_allocations(
            yonas_df, callan_df
        )
        
        if nam_df.height > 0:
            yonas_nam_common, yonas_nam_diffs = self.compare_yonas_vs_nam(yonas_df, nam_df)
            
            if callan_df.height > 0:
                callan_nam_common, callan_nam_diffs = self.compare_callan_vs_nam(callan_df, nam_df)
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
        print(f"\nPairwise Comparisons:")
        print(f"  Yonas vs Callan - Common: {yonas_callan_common}, Significant diffs: {yonas_callan_diffs}")
        print(f"  Yonas vs Nam - Common: {yonas_nam_common}, Significant diffs: {yonas_nam_diffs}")
        print(f"  Callan vs Nam - Common: {callan_nam_common}, Significant diffs: {callan_nam_diffs}")

        if self.errors:
            print(f"\n❌ {len(self.errors)} error(s) occurred:")
            for error in self.errors:
                print(f"   {error}")
        else:
            print(f"\n✅ 3-way comparison completed successfully!")

        print(f"\n📁 Check {self.output_dir} for detailed logs.")
        return len(self.errors) == 0


def main():
    """Main comparison runner."""
    comparison = Top100Comparison()
    success = comparison.run_comparison()
    return 0 if success else 1


if __name__ == "__main__":
    import sys

    sys.exit(main())
