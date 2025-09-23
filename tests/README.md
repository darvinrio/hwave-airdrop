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

#### `test_csv_comparison.py` - Main Comparison Engine

Comprehensive comparison between current and backup CSV files:

- **Address Set Comparison**: New/removed addresses
- **Allocation Differences**: DeFi, HWHYPE, referral bonus changes
- **Wave Column Analysis**: Exact matching with difference reporting
- **Dual Implementation**: Polars Decimal vs Python native validation

**Key Findings:**
- 99.83% exact matches in wave columns (7,437/7,450 addresses)
- 13 addresses with wave differences identified
- 1 major change (+603.31 WAVE) correlated with earn protocol
- 12 minor precision adjustments (±0.000001 WAVE)

#### `exact_wave_matches.py` - Zero-Tolerance Matching

String-based exact comparison for wave columns:

- Tests for perfect string matches (no floating-point tolerance)
- Identifies addresses with any wave allocation differences
- Provides breakdown of exact vs non-exact matches

#### `detailed_diff_analysis.py` - Address-Level Changes

Deep analysis of allocation changes:

- Address-by-address comparison of all columns
- Identifies which specific allocations changed
- Correlates changes with protocol participation data

#### `wave_diff_earn_overlap.py` - Earn Protocol Investigation

Analyzes correlation between wave differences and earn protocol participation:

- Loads HWHLP protocol data from cache
- Identifies overlap between addresses with wave changes and earn protocol users
- Discovered perfect 1:1 correlation for earn protocol points

#### `all_wave_diffs_analysis.py` - Comprehensive Wave Analysis

Complete analysis of all 13 addresses with wave differences:

- **Major Change**: 1 address (0x661691EF...) with +603.31 WAVE matching earn protocol points
- **Minor Changes**: 12 addresses with ±0.000001 WAVE precision adjustments
- **Protocol Integration**: Links wave changes to HWHLP earn protocol participation

## Running Tests

### Export Tests

```bash
# From project root
uv run tests/export/test_export.py
uv run tests/export/main.py
```

### CSV Comparison Tests

```bash
# Main comparison test
uv run tests/test_csv_comparison.py

# Simple comparison runner
uv run tests/compare_csv.py

# Zero-tolerance exact matching
uv run tests/exact_wave_matches.py

# Address-level difference analysis
uv run tests/detailed_diff_analysis.py

# Earn protocol correlation analysis
uv run tests/wave_diff_earn_overlap.py

# Comprehensive wave difference analysis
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