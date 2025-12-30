# Hyperlend Sense Checks

This module provides comprehensive validation for the Hyperlend points distribution pipeline.

## Overview

The sense checks validate data integrity, business logic, and data quality at each stage of the pipeline:

1. **Points Data Integrity** - Validates Hyperlend epoch data
2. **Blacklist Filter Results** - Ensures filtering works correctly
3. **Destructed Data** - Validates invariant calculations
4. **Ratio Calculation** - Checks point distribution ratios
5. **Points Conservation** - Ensures total points match (critical)
6. **Final Distribution** - Validates wallet-level aggregations

## Files

- **`hyperlend_sense_checks.py`** - Core validation functions
- **`run_sense_checks.py`** - Standalone script to validate CSV outputs
- **`hyperlend_main.py`** - Main pipeline (now uses sense checks module)

## Usage

### During Pipeline Execution

Sense checks run automatically when you execute the main pipeline:

```bash
uv run python hyperlend_main.py
```

### Standalone Validation

To validate existing CSV files without re-running the pipeline:

```bash
uv run python run_sense_checks.py
```

This is useful for:
- Validating data after manual edits
- Auditing historical runs
- Quick verification without full pipeline execution

## What Gets Checked

### 1. Points Data Integrity
- ✓ DataFrame is not empty
- ✓ No null values in `totalPoints` or `epoch`
- ✓ No overlapping epochs (prevents double-counting)

### 2. Blacklist Filter Results
- ✓ At least some addresses remain after filtering
- ✓ Reports number of addresses filtered

### 3. Destructed Data
- ✓ DataFrame is not empty after destructing
- ✓ No negative `hwhype_invariant` values

### 4. Ratio Calculation
- ✓ Ratios calculated for all epochs
- ✓ No null or infinite ratios
- ✓ All ratios are positive
- ⚠ Warns if any epochs have zero invariant

### 5. Points Conservation (CRITICAL)
- ✓ Total distributed points equals total available from Hyperlend
- ✓ Tolerance: < 0.01% difference (allows for floating-point errors)

This is the most important check - it ensures no points are lost or created during distribution.

### 6. Final Distribution
- ✓ No duplicate wallet addresses
- ✓ No negative points
- ✓ Aggregated total matches distributed total

## Adding New Checks

To add a new sense check:

1. Add a function to `hyperlend_sense_checks.py`:
```python
def check_my_validation(df: pl.DataFrame) -> None:
    """Validate my custom logic.
    
    Args:
        df: DataFrame to validate
        
    Raises:
        AssertionError: If validation fails
    """
    assert len(df) > 0, "DataFrame is empty!"
    logger.info("✓ My check passed")
```

2. Import and use in `hyperlend_main.py`:
```python
from hyperlend_sense_checks import check_my_validation

# ... later in the code
check_my_validation(my_df.collect())
```

3. Add to `run_all_checks_from_csv()` if it should run standalone

## Error Handling

All checks use `assert` statements with descriptive error messages. When a check fails:

- Pipeline execution stops immediately
- Error message explains what failed and why
- Logs show which checks passed before the failure

Example error:
```
AssertionError: Points conservation failed! Distributed: 1000000, Available: 999500, Diff: 500 (0.0500%)
```

## Best Practices

1. **Run checks after major changes** - Use `run_sense_checks.py` to validate
2. **Don't skip checks** - They catch data quality issues early
3. **Monitor warnings** - Yellow ⚠ warnings indicate potential issues
4. **Investigate failures** - Check CSV outputs to debug issues
