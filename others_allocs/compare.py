import polars as pl
import os
from datetime import datetime
from decimal import Decimal
import shutil

def main():
    # File paths
    final_csv_path = "export/final_distributed_summary.csv"
    nampham_csv_path = "others_allocs/src/nampham.csv"

    # Create logs directory
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_dir = f"logs/comparison_nampham_{timestamp}"
    os.makedirs(log_dir, exist_ok=True)
    print(f"Created log directory: {log_dir}")

    # Read CSVs
    print("Reading CSV files...")
    try:
        # Schema overrides to handle large integers (Wei) as strings
        final_schema_overrides = {
            "defi_hwave_wei": pl.String,
            "bonus_hwave_wei": pl.String,
            "total_hwave_wei": pl.String,
            "hwhype_bonus_hwave_wei": pl.String,
            "eligible_hype_invariant": pl.String,
            "defi_wave": pl.String, # Read as string to ensure decimal precision
            "bonus_wave": pl.String
        }
        
        nampham_schema_overrides = {
            "Allocation": pl.String,
            "Defi Allocation": pl.String,
            "Top Bonus Allocation": pl.String,
            "Defi Points": pl.String,
            "Top Bonus Points": pl.String
        }

        df_final = pl.read_csv(final_csv_path, infer_schema_length=10000, schema_overrides=final_schema_overrides)
        df_nampham = pl.read_csv(nampham_csv_path, infer_schema_length=10000, schema_overrides=nampham_schema_overrides).filter(pl.col("Allocation").ne("0"))

        # print(df_nampham.head(5))
    except Exception as e:
        print(f"Error reading CSV files: {e}")
        return

    # Normalize addresses (lowercase)
    df_final = df_final.with_columns(pl.col("wallet_address").str.to_lowercase().alias("address_lower"))
    df_nampham = df_nampham.with_columns(pl.col("Address").str.to_lowercase().alias("address_lower"))

    # 1. Compare Number of Addresses
    print("Comparing addresses...")
    final_addrs = set(df_final["address_lower"].to_list())
    nampham_addrs = set(df_nampham["address_lower"].to_list())

    missing_in_nampham = final_addrs - nampham_addrs
    missing_in_final = nampham_addrs - final_addrs

    with open(f"{log_dir}/1_address_comparison.txt", "w") as f:
        f.write(f"Address Comparison Summary\n")
        f.write(f"==========================\n")
        f.write(f"Total addresses in final_distributed: {len(final_addrs)}\n")
        f.write(f"Total addresses in nampham: {len(nampham_addrs)}\n")
        f.write(f"Addresses in final but missing in nampham: {len(missing_in_nampham)}\n")
        f.write(f"Addresses in nampham but missing in final: {len(missing_in_final)}\n\n")
        
        if missing_in_nampham:
            f.write(f"--- Addresses present in Final but MISSING in Nampham ({len(missing_in_nampham)}) ---\n")
            for addr in sorted(list(missing_in_nampham)):
                f.write(f"{addr}\n")
            f.write("\n")
            
        if missing_in_final:
            f.write(f"--- Addresses present in Nampham but MISSING in Final ({len(missing_in_final)}) ---\n")
            for addr in sorted(list(missing_in_final)):
                f.write(f"{addr}\n")

    # Join DataFrames for value comparison
    # We only compare addresses present in both for values
    common_addrs = final_addrs.intersection(nampham_addrs)
    print(f"Found {len(common_addrs)} common addresses for value comparison.")

    # Filter both DFs to common addresses and join
    df_final_common = df_final.filter(pl.col("address_lower").is_in(common_addrs))
    df_nampham_common = df_nampham.filter(pl.col("address_lower").is_in(common_addrs))

    # Join on address_lower
    df_joined = df_final_common.join(
        df_nampham_common, 
        on="address_lower", 
        how="inner",
        suffix="_nampham"
    )

    # Helper function to compare columns
    def compare_columns(df, col_final, col_nampham, comparison_name):
        print(f"Comparing {comparison_name}: {col_final} vs {col_nampham}...")
        
        mismatches = []
        
        # Create a temporary DF for this comparison
        # We use select to get only relevant columns
        temp_df = df.select(["address_lower", col_final, col_nampham])
        
        for row in temp_df.iter_rows(named=True):
            addr = row["address_lower"]
            val_final_raw = row[col_final]
            val_nampham_raw = row[col_nampham]
            
            # Convert to Decimal for comparison
            try:
                val_final = Decimal(str(val_final_raw)) if val_final_raw is not None else Decimal(0)
            except:
                val_final = Decimal(0)
                
            try:
                val_nampham = Decimal(str(val_nampham_raw)) if val_nampham_raw is not None else Decimal(0)
            except:
                val_nampham = Decimal(0)
            
            # Calculate difference
            diff = val_final - val_nampham
            
            # Check if difference is significant (allow small float tolerance for points, 0 for wei)
            is_wei = "wei" in col_final.lower() or "allocation" in col_nampham.lower()
            
            # Use a slightly larger epsilon for float points to avoid floating point artifacts
            # But for WEI (integers), it should be 0.
            threshold = Decimal("0") if is_wei else Decimal("1e-4")
            
            if abs(diff) > threshold:
                mismatches.append({
                    "address": addr,
                    "final_value": val_final,
                    "nampham_value": val_nampham,
                    "diff": diff
                })
                
        # Write results
        filename = f"{log_dir}/{comparison_name.replace(' ', '_').lower()}.txt"
        with open(filename, "w") as f:
            f.write(f"{comparison_name} Comparison\n")
            f.write(f"================================\n")
            f.write(f"Column Final: {col_final}\n")
            f.write(f"Column Nampham: {col_nampham}\n")
            f.write(f"Total addresses compared: {len(df)}\n")
            f.write(f"Total mismatches: {len(mismatches)}\n\n")
            
            if mismatches:
                f.write(f"{'Address':<42} | {'Final Value':<30} | {'Nampham Value':<30} | {'Difference':<30}\n")
                f.write("-" * 138 + "\n")
                for m in mismatches:
                    f.write(f"{m['address']:<42} | {str(m['final_value']):<30} | {str(m['nampham_value']):<30} | {str(m['diff']):<30}\n")
        
        return len(mismatches)

    # 2. defi_wave vs Defi Points
    compare_columns(df_joined, "defi_wave", "Defi Points", "2_Defi_Wave_vs_Defi_Points")

    # 3. defi_hwave_wei vs Defi Allocation
    compare_columns(df_joined, "defi_hwave_wei", "Defi Allocation", "3_Defi_Hwave_Wei_vs_Defi_Allocation")

    # 4. bonus_wave vs Top Bonus Points
    compare_columns(df_joined, "bonus_wave", "Top Bonus Points", "4_Bonus_Wave_vs_Top_Bonus_Points")

    # 5. bonus_hwave_wei vs Top Bonus Allocation
    compare_columns(df_joined, "bonus_hwave_wei", "Top Bonus Allocation", "5_Bonus_Hwave_Wei_vs_Top_Bonus_Allocation")

    print("Comparison complete. Check logs directory.")

if __name__ == "__main__":
    main()
