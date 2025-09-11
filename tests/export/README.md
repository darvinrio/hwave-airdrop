# Export Tests

This directory contains tests for validating the final export data from the Hyperwave airdrop distribution.

## Dual Implementation Testing

These tests use **dual implementations** for all numerical operations to ensure consistency:

1. **Polars approach**: Using `pl.Decimal(38,0)` for large integers and `pl.Decimal(None, 6)` for floating point arithmetic
2. **Python approach**: Using native `int()` and `float()` operations on list data

This mirrors the approach used in `main.py` and ensures that both number implementations produce identical results.

## Files

- `test_export.py` - Main test suite with validation logic
- `main.py` - Simple test runner script
- `README.md` - This documentation

## Tests Included

### CSV Structure Test

- Verifies that `final_distributed_summary.csv` loads successfully
- Checks for all expected columns as defined in the export README

### CSV Allocation Tests

- **DeFi Allocation**: Verifies `sum(defi_hwave_wei) = 130M HWAVE` (in wei)
- **HWHYPE Allocation**: Verifies `sum(hwhype_bonus_hwave_wei) = 20M HWAVE` (in wei)
- **Referral Allocation**: Verifies `sum(referral_bonus_hwave_wei) = 10M HWAVE` (in wei)
- **Total Allocation**: Verifies `sum(total_hwave_wei) = 160M HWAVE` (in wei)
- **Top 100 Count**: Verifies exactly 100 addresses have non-zero referral bonuses
- **Implementation Consistency**: Validates Polars and Python calculations match

### Sybil Logic Test

- Ensures no address marked as `is_sybil = True` has `total_wave > defi_wave`
- Validates that sybil addresses only receive base DeFi allocation without bonuses
- **Implementation Consistency**: Tests logic using both Polars and Python operations

### Merkle Leaves Test

- Validates that `sum(wei_value)` in `leaves_summary.json` equals 160M HWAVE (in wei)
- Ensures consistency between CSV and JSON export files
- **Implementation Consistency**: Compares Polars Decimal vs Python int summation

## Running Tests

From the project root directory:

```bash
# Run tests directly
python tests/export/test_export.py

# Or use the runner
python tests/export/main.py

# Or with uv
uv run tests/export/test_export.py
```

## Expected Output

**Success (shows all passed tests with compact numbers):**

```txt
Running export tests...

✅ All 8 tests passed!
✅ CSV Structure - 25 columns, 7,451 rows
✅ DeFi Allocation - 130M HWAVE
✅ HWHYPE Allocation - 20M HWAVE
✅ Referral Allocation - 10M HWAVE
✅ Total Allocation - 160M HWAVE
✅ Top 100 Count - 100 referral bonuses
✅ Sybil Logic - 0 sybil addresses found
✅ Merkle Leaves Sum - 160M HWAVE
```

**Failure (only shows failing tests):**

```txt
Running export tests...

3 test(s) failed:
❌ DeFi Allocation: Expected 130000000000000000000000000 wei, got 129999999999999999999999999 wei (diff: -1)
❌ DeFi Allocation Consistency: Polars sum (130000000000000000000000000) != Python sum (129999999999999999999999999)
❌ Top 100 Count: Expected 100 non-zero referral bonuses, got 99
```

## Test Philosophy

- **Smart reporting**: Shows detailed passed tests when all pass, only failures when some fail
- **Precise validation**: Uses exact wei calculations for token amounts
- **Comprehensive coverage**: Tests both CSV and JSON export formats
- **Implementation consistency**: Validates both Polars and Python give same results
- **Fast execution**: Focused on essential validations without excessive checking

## Notes

- All token amounts are validated in wei (1 HWAVE = 10^18 wei)
- Tests assume 18-decimal precision for HWAVE tokens
- Sybil detection logic ensures fair distribution without bonus abuse
- Merkle tree validation ensures consistency between export formats
- Dual implementation testing catches numerical inconsistencies between Polars and Python
