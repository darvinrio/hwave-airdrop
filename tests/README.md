# Hyperwave Airdrop Tests

This directory contains comprehensive test suites for validating the Hyperwave airdrop distribution data.

## Directory Structure

```
tests/
├── export/                     # Final export validation tests
│   ├── test_export.py         # Main export validation suite
│   ├── main.py                # Export test runner
│   └── README.md              # Export test documentation
├── hist_v_latest/            # Historical vs latest data comparison
├── intergrations_detect/     # Integration detection tests
├── sum/                      # Sum validation tests
├── test_csv_comparison.py    # CSV comparison between current and backup
├── compare_csv.py            # Simple CSV comparison runner
├── exact_wave_matches.py     # Zero-tolerance wave column matching
├── detailed_diff_analysis.py # Address-level difference analysis
├── wave_diff_earn_overlap.py # Earn protocol correlation analysis
├── all_wave_diffs_analysis.py # Comprehensive wave difference analysis
└── README.md                 # This documentation
```

## Test Categories

### 1. Export Validation Tests (`export/`)

These tests validate the final export data format and allocations:

- **CSV Structure**: Column validation and data integrity
- **Allocation Totals**: DeFi (130M), HWHYPE (20M), Referral (10M) = 160M HWAVE total
- **Top 100 Logic**: Exactly 100 addresses with referral bonuses
- **Sybil Logic**: No bonuses for sybil-marked addresses
- **Merkle Consistency**: JSON export matches CSV totals

### 2. CSV Comparison Tests

These tests compare current output against backup data to detect changes:

#### `comprehensive_csv_comparison.py` - Complete Comparison Analysis

**🎯 RECOMMENDED: Use this comprehensive script for complete analysis**

Single comprehensive script that combines all comparison functionality:

- **Address Set Comparison**: New/removed addresses between files
- **HWAVE Allocation Changes**: Wei-based token allocation differences with top changes
- **Wave Column Precision**: Exact string-based matching with zero tolerance
- **Comprehensive Logging**: All results saved to `logs/comprehensive_comparison/`
- **Dual Implementation**: Polars Decimal vs Python native validation

**Key Features:**
- Three-dimensional analysis: addresses, allocations, and wave precision
- Complete logging similar to `point_compare.py` structure
- Individual log files for each analysis type
- Top 10 changes ranking by magnitude
- Perfect vs partial match breakdown
- Net change summaries across all allocation types

**Key Findings:**
- 99.85% exact matches in wave columns (7,441/7,452 addresses)
- 13 addresses with wave differences (all precision-related)
- 99.10% of addresses have allocation changes (precision adjustments)
- Zero net change in total allocations (precision balances out)

## Running Tests

### Export Tests

```bash
# From project root
uv run tests/export/test_export.py
uv run tests/export/main.py
```

### CSV Comparison Tests

```bash
# 🎯 RECOMMENDED: Comprehensive analysis (covers all comparison aspects)
uv run tests/comprehensive_csv_comparison.py

# Legacy individual scripts (now mostly redundant)
uv run tests/test_csv_comparison.py
uv run tests/compare_csv.py
uv run tests/exact_wave_matches.py
uv run tests/detailed_diff_analysis.py
uv run tests/wave_diff_earn_overlap.py
uv run tests/all_wave_diffs_analysis.py
```

## Key Test Results Summary

### Export Validation Results
- ✅ All allocation totals correct (160M HWAVE)
- ✅ Exactly 100 referral bonuses
- ✅ No sybil bonus violations
- ✅ Merkle tree consistency validated

### CSV Comparison Results
- ✅ 99.83% exact wave matches (7,437/7,450 addresses)
- ✅ 13 addresses with differences identified and analyzed
- ✅ 1 major earn protocol integration (+603.31 WAVE)
- ✅ 12 minor precision adjustments (±0.000001 WAVE)
- ✅ Perfect correlation between earn protocol points and wave changes

### Data Integrity Findings
- **Earn Protocol Integration**: Successfully integrated with 1:1 point correlation
- **Precision Handling**: Minor floating-point precision differences resolved
- **Address Coverage**: All addresses accounted for with no missing allocations
- **Bonus Logic**: Referral and HWHYPE bonuses applied correctly

## Test Architecture

### Dual Implementation Validation

All tests use dual implementations for numerical consistency:

1. **Polars Approach**: `pl.Decimal(38,0)` for wei, `pl.Decimal(None,6)` for floats
2. **Python Approach**: Native `int()` and `float()` operations

This ensures both number handling approaches produce identical results.

### Comparison Methodology

- **Exact String Matching**: Zero-tolerance comparison for wave columns
- **Wei Precision**: All token amounts validated in wei (18 decimals)
- **Protocol Integration**: HWHLP cache data correlation
- **Address Tracking**: Complete address-by-address change analysis

### Error Reporting

- **Smart Output**: Shows all tests when passing, only failures when failing
- **Detailed Diffs**: Address-level change breakdowns
- **Protocol Context**: Links changes to protocol participation
- **Precision Details**: Exact difference amounts reported

## Prerequisites

- Python 3.8+
- Required packages: `polars`, `decimal` (standard library)
- Backup CSV files in expected locations
- HWHLP cache data for protocol analysis

## Notes

- All token amounts validated in wei (1 HWAVE = 10^18 wei)
- Tests assume 18-decimal precision for HWAVE tokens
- Backup comparison requires `output/1_latest_backup.csv`
- Protocol analysis uses `cache/data/1_hwhlp_999__account_latest_endpoint.csv`
- Wave differences primarily from earn protocol integration and precision adjustments