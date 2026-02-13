import os
from datetime import datetime
from decimal import Decimal

import polars as pl


def main():
    # File paths
    yonas_csv_path = "export/final_distributed_summary.csv"
    nampham_csv_path = "others_allocs/src/nampham.csv"
    callan_csv_path = "others_allocs/src/callan.csv"

    # Create logs directory
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_dir = f"logs/comparison_{timestamp}"
    os.makedirs(log_dir, exist_ok=True)
    print(f"Created log directory: {log_dir}")

    # Read CSVs
    print("Reading CSV files...")
    try:
        # Schema overrides to handle large integers (Wei) as strings
        yonas_schema_overrides = {
            "defi_hwave_wei": pl.String,
            "bonus_hwave_wei": pl.String,
            "total_hwave_wei": pl.String,
            "hwhype_bonus_hwave_wei": pl.String,
            "eligible_hype_invariant": pl.String,
            "defi_wave": pl.String,  # Read as string to ensure decimal precision
            "bonus_wave": pl.String,
        }

        nampham_schema_overrides = {
            "Allocation": pl.String,
            "Defi Allocation": pl.String,
            "Top Bonus Allocation": pl.String,
            "HwHype Allocation": pl.String,
            "Defi Points": pl.String,
            "Top Bonus Points": pl.String,
        }

        df_yonas = pl.read_csv(
            yonas_csv_path,
            infer_schema_length=10000,
            schema_overrides=yonas_schema_overrides,
        )
        df_callan = pl.read_csv(
            callan_csv_path,
            infer_schema_length=10000,
            schema_overrides=yonas_schema_overrides,
        )
        df_nampham = pl.read_csv(
            nampham_csv_path,
            infer_schema_length=10000,
            schema_overrides=nampham_schema_overrides,
        ).filter(pl.col("Allocation").ne("0"))

        # print(df_nampham.head(5))
    except Exception as e:
        print(f"Error reading CSV files: {e}")
        return

    # Normalize addresses (lowercase)
    df_yonas = df_yonas.with_columns(
        pl.col("wallet_address").str.to_lowercase().alias("address_lower")
    )
    df_nampham = df_nampham.with_columns(
        pl.col("Address").str.to_lowercase().alias("address_lower")
    )
    df_callan = df_callan.with_columns(
        pl.col("wallet_address").str.to_lowercase().alias("address_lower")
    )

    # 1. Compare Number of Addresses
    print("Comparing addresses...")
    yonas_addrs = set(df_yonas["address_lower"].to_list())
    nampham_addrs = set(df_nampham["address_lower"].to_list())
    callan_addrs = set(df_callan["address_lower"].to_list())

    missing_in_nampham = yonas_addrs - nampham_addrs
    missing_in_callan = yonas_addrs - callan_addrs
    missing_in_yonas_v_nampham = nampham_addrs - yonas_addrs
    missing_in_yonas_v_callan = callan_addrs - yonas_addrs

    with open(f"{log_dir}/1_address_comparison.txt", "w") as f:
        f.write("Address Comparison Summary\n")
        f.write("==========================\n")
        f.write(f"Total addresses in yonas_distributed: {len(yonas_addrs)}\n")
        f.write(f"Total addresses in nampham: {len(nampham_addrs)}\n")
        f.write(f"Total addresses in callan: {len(callan_addrs)}\n")
        f.write(
            f"Addresses in yonas but missing in nampham: {len(missing_in_nampham)}\n"
        )
        f.write(
            f"Addresses in nampham but missing in yonas: {len(missing_in_yonas_v_nampham)}\n\n"
        )
        f.write(f"Addresses in yonas but missing in callan: {len(missing_in_callan)}\n")
        f.write(
            f"Addresses in callan but missing in yonas: {len(missing_in_yonas_v_callan)}\n\n"
        )

        if missing_in_nampham:
            f.write(
                f"--- Addresses present in yonas but MISSING in Nampham ({len(missing_in_nampham)}) ---\n"
            )
            for addr in sorted(list(missing_in_nampham)):
                f.write(f"{addr}\n")
            f.write("\n")

        if missing_in_yonas_v_nampham:
            f.write(
                f"--- Addresses present in Nampham but MISSING in yonas ({len(missing_in_yonas_v_nampham)}) ---\n"
            )
            for addr in sorted(list(missing_in_yonas_v_nampham)):
                f.write(f"{addr}\n")

        if missing_in_callan:
            f.write(
                f"--- Addresses present in yonas but MISSING in Callan ({len(missing_in_callan)}) ---\n"
            )
            for addr in sorted(list(missing_in_callan)):
                f.write(f"{addr}\n")
            f.write("\n")

        if missing_in_yonas_v_callan:
            f.write(
                f"--- Addresses present in Callan but MISSING in yonas ({len(missing_in_yonas_v_callan)}) ---\n"
            )
            for addr in sorted(list(missing_in_yonas_v_callan)):
                f.write(f"{addr}\n")

    # Join DataFrames for value comparison
    # We only compare addresses present in both for values
    common_addrs_nampham = yonas_addrs.intersection(nampham_addrs)
    common_addrs_callan = yonas_addrs.intersection(callan_addrs)
    print(
        f"Found {len(common_addrs_nampham)} common addresses in nampham for value comparison."
    )
    print(
        f"Found {len(common_addrs_callan)} common addresses in callan for value comparison."
    )

    # Filter both DFs to common addresses and join
    df_yonas_common = df_yonas.filter(
        pl.col("address_lower").is_in(common_addrs_nampham)
    )
    df_nampham_common = df_nampham.filter(
        pl.col("address_lower").is_in(common_addrs_nampham)
    )
    df_callan_common = df_callan.filter(
        pl.col("address_lower").is_in(common_addrs_callan)
    )

    # Join on address_lower
    df_nampham_joined = df_yonas_common.join(
        df_nampham_common, on="address_lower", how="inner", suffix="_nampham"
    )
    df_callan_joined = df_yonas_common.join(
        df_callan_common, on="address_lower", how="inner", suffix="_callan"
    )
    print(df_callan_joined.columns)

    # Helper function to compare columns
    def compare_columns(df, col_yonas, col_other, comparison_name, other_name):
        print(f"Comparing {comparison_name}: {col_yonas} vs {col_other}...")

        mismatches = []

        # Create a temporary DF for this comparison
        # We use select to get only relevant columns
        temp_df = df.select(["address_lower", col_yonas, col_other])

        for row in temp_df.iter_rows(named=True):
            addr = row["address_lower"]
            val_yonas_raw = row[col_yonas]
            val_other_raw = row[col_other]

            # Convert to Decimal for comparison
            try:
                val_yonas = (
                    Decimal(str(val_yonas_raw))
                    if val_yonas_raw is not None
                    else Decimal(0)
                )
            except Exception as e:
                print(f"Error converting yonas value: {e}")
                val_yonas = Decimal(0)

            try:
                val_other = (
                    Decimal(str(val_other_raw))
                    if val_other_raw is not None
                    else Decimal(0)
                )
            except Exception as e:
                print(f"Error converting other value: {e}")
                val_other = Decimal(0)

            # Calculate difference
            diff = val_yonas - val_other

            # Check if difference is significant (allow small float tolerance for points, 0 for wei)
            is_wei = "wei" in col_yonas.lower() or "allocation" in col_other.lower()

            # Use a slightly larger epsilon for float points to avoid floating point artifacts
            # But for WEI (integers), it should be 0.
            threshold = Decimal("0") if is_wei else Decimal("1e-4")

            if abs(diff) > threshold:
                mismatches.append(
                    {
                        "address": addr,
                        "yonas_value": val_yonas,
                        "other_value": val_other,
                        "diff": diff,
                    }
                )

        # Write results
        filename = (
            f"{log_dir}/{other_name}_{comparison_name.replace(' ', '_').lower()}.txt"
        )
        with open(filename, "w") as f:
            f.write(f"{comparison_name} Comparison\n")
            f.write("================================\n")
            f.write(f"Column yonas: {col_yonas}\n")
            f.write(f"Column {other_name}: {col_other}\n")
            f.write(f"Total addresses compared: {len(df)}\n")
            f.write(f"Total mismatches: {len(mismatches)}\n\n")

            if mismatches:
                f.write(
                    f"{'Address':<42} | {'yonas Value':<30} | {other_name + ' Value':<30} | {'Difference':<30}\n"
                )
                f.write("-" * 138 + "\n")
                for m in mismatches:
                    f.write(
                        f"{m['address']:<42} | {str(m['yonas_value']):<30} | {str(m['other_value']):<30} | {str(m['diff']):<30}\n"
                    )

        return len(mismatches)

    # 2. defi_wave vs Defi Points
    compare_columns(
        df_nampham_joined,
        "defi_wave",
        "Defi Points",
        "2_Defi_Wave_vs_Defi_Points",
        "nampham",
    )

    # 3. defi_hwave_wei vs Defi Allocation
    compare_columns(
        df_nampham_joined,
        "defi_hwave_wei",
        "Defi Allocation",
        "3_Defi_Hwave_Wei_vs_Defi_Allocation",
        "nampham",
    )

    # 4. bonus_wave vs Top Bonus Points
    compare_columns(
        df_nampham_joined,
        "bonus_wave",
        "Top Bonus Points",
        "4_Bonus_Wave_vs_Top_Bonus_Points",
        "nampham",
    )

    # 5. bonus_hwave_wei vs Top Bonus Allocation
    compare_columns(
        df_nampham_joined,
        "bonus_hwave_wei",
        "Top Bonus Allocation",
        "5_Bonus_Hwave_Wei_vs_Top_Bonus_Allocation",
        "nampham",
    )

    # now for callan
    compare_columns(
        df_callan_joined,
        "defi_wave",
        "defi_wave_callan",
        "2_Defi_Wave_vs_Defi_Points",
        "callan",
    )
    compare_columns(
        df_callan_joined,
        "defi_hwave_wei",
        "defi_hwave_wei_callan",
        "3_Defi_Hwave_Wei_vs_Defi_Allocation",
        "callan",
    )
    compare_columns(
        df_callan_joined,
        "bonus_wave",
        "bonus_wave_callan",
        "4_Bonus_Wave_vs_Top_Bonus_Points",
        "callan",
    )
    compare_columns(
        df_callan_joined,
        "bonus_hwave_wei",
        "bonus_hwave_wei_callan",
        "5_Bonus_Hwave_Wei_vs_Top_Bonus_Allocation",
        "callan",
    )

    print("Comparison complete. Check logs directory.")


if __name__ == "__main__":
    main()
