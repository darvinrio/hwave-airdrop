"""Sense checks for Hyperlend points distribution pipeline.

This module provides validation functions that can be used both during
pipeline execution and independently on saved CSV files.
"""

from hyperlend_config import HYPERLEND_S2_SNAPSHOT_DATE_END
from hyperlend_config import HYPERLEND_S2_SNAPSHOT_DATE_START
from utils.millify import fmt_number
import polars as pl
from loguru import logger
import sys

from hyperlend_config import DECIMAL_PRECISION, OUTPUT_DIR


def check_points_data_integrity(df: pl.DataFrame) -> None:
    """Validate points data integrity.

    Args:
        df: Points DataFrame with columns: totalPoints, epoch, start, end

    Raises:
        AssertionError: If validation fails
    """
    # Check not empty
    assert len(df) > 0, "Points DataFrame is empty!"
    logger.info(f"✅ Points data loaded: {len(df)} epochs")

    # Check for null values in critical columns
    null_counts = df.select(
        pl.col("totalPoints").is_null().sum().alias("totalPoints_nulls"),
        pl.col("epoch").is_null().sum().alias("epoch_nulls"),
    ).row(0)
    assert null_counts[0] == 0, f"Found {null_counts[0]} null totalPoints"
    assert null_counts[1] == 0, f"Found {null_counts[1]} null epochs"
    logger.info("✅ No null values in critical points columns")

    # Check for epoch overlaps
    epoch_check = (
        df.sort("start")
        .with_columns(pl.col("start").shift(-1).alias("next_start"))
        .filter(pl.col("next_start").is_not_null())
        .filter(pl.col("end") > pl.col("next_start"))
    )
    assert len(epoch_check) == 0, f"Found {len(epoch_check)} overlapping epochs"
    logger.info("✅ No overlapping epochs detected")


def check_blacklist_filter_results(pre_df: pl.DataFrame, post_df: pl.DataFrame) -> None:
    """Validate blacklist filtering results.

    Args:
        pre_df: DataFrame before filtering
        post_df: DataFrame after filtering

    Raises:
        AssertionError: If all addresses were filtered out
    """
    pre_count = len(pre_df)
    post_count = len(post_df)
    assert post_count > 0, "All addresses were filtered out!"
    logger.info(
        f"✅ Blacklist filter: {pre_count - post_count} addresses removed, {post_count} remaining"
    )


def check_destructed_data(df: pl.DataFrame) -> None:
    """Validate destructed points data.

    Args:
        df: Destructed DataFrame with hwhype_invariant column

    Raises:
        AssertionError: If validation fails
    """
    assert len(df) > 0, "Destructed DataFrame is empty!"
    logger.info(f"✅ Destructed data: {len(df)} rows")

    # Check for negative invariants
    negative_invariants = (
        df.filter(pl.col("hwhype_invariant") < 0).select(pl.len()).item()
    )
    assert negative_invariants == 0, (
        f"Found {negative_invariants} negative invariant values!"
    )
    logger.info("✅ No negative invariants detected")


def check_ratio_calculation(df: pl.DataFrame, max_ratio: float = 1000000) -> None:
    """Validate ratio calculation results.

    Args:
        df: Ratio DataFrame with columns: epoch, totalPoints, hwhype_invariant, ratio
        max_ratio: Maximum allowed ratio value to check for infinity # cause pl.Decimal doesnt llow infinity check

    Raises:
        AssertionError: If validation fails
    """
    assert len(df) > 0, "Ratio DataFrame is empty!"
    logger.info(f"✅ Ratio data calculated: {len(df)} epochs")

    # Check for null or infinite ratios
    null_ratio_count = df.filter(pl.col("ratio").is_null()).select(pl.len()).item()
    inf_ratio_count = (
        df.filter(
            pl.col("ratio").ge(
                pl.lit(max_ratio).cast(pl.Decimal(None, DECIMAL_PRECISION))
            )
        )
        .select(pl.len())
        .item()
    )
    assert null_ratio_count == 0, f"Found {null_ratio_count} null ratios"
    assert inf_ratio_count == 0, f"Found {inf_ratio_count} infinite ratios"
    logger.info("✅ No null or infinite ratios")

    # Check for negative ratios
    negative_ratio_count = df.filter(pl.col("ratio") < 0).select(pl.len()).item()
    assert negative_ratio_count == 0, f"Found {negative_ratio_count} negative ratios"
    logger.info("✅ All ratios are positive")

    # Warn about zero invariants
    epochs_with_zero_invariant = (
        df.filter(pl.col("hwhype_invariant") == 0).select(pl.len()).item()
    )
    if epochs_with_zero_invariant > 0:
        logger.warning(
            f"⚠️ Found {epochs_with_zero_invariant} epochs with zero invariant"
        )


def get_ratio_bounds(df: pl.DataFrame) -> tuple[float, float]:
    """Extract minimum and maximum ratio values from epoch data.

    Args:
        df: Ratio DataFrame with ratio column

    Returns:
        Tuple of (min_ratio, max_ratio) from epoch data

    Raises:
        AssertionError: If DataFrame is empty
    """
    assert len(df) > 0, "Cannot calculate ratio bounds from empty DataFrame"

    min_ratio = float(df.select(pl.col("ratio").min()).item())
    max_ratio = float(df.select(pl.col("ratio").max()).item())

    logger.info(
        f"✅ Ratio bounds from epochs: min={min_ratio:.10f}, max={max_ratio:.10f}"
    )

    return min_ratio, max_ratio


def check_historical_distribution_ratios(
    dist_df: pl.DataFrame, min_ratio: float, max_ratio: float
) -> None:
    """Validate that all ratios in historical distribution are within epoch bounds.

    Args:
        dist_df: Historical distribution DataFrame with ratio column
        min_ratio: Minimum ratio from epoch data
        max_ratio: Maximum ratio from epoch data

    Raises:
        AssertionError: If any ratio is outside bounds
    """
    # Check for ratios outside bounds
    below_min = dist_df.filter(pl.col("ratio") < min_ratio).select(pl.len()).item()
    above_max = dist_df.filter(pl.col("ratio") > max_ratio).select(pl.len()).item()

    assert below_min == 0, f"Found {below_min} ratios below minimum {min_ratio:.10f}"
    assert above_max == 0, f"Found {above_max} ratios above maximum {max_ratio:.10f}"

    logger.info(
        f"✅ All {len(dist_df)} historical distribution ratios within bounds "
        f"[{min_ratio:.10f}, {max_ratio:.10f}]"
    )


def check_points_conservation(
    dist_df: pl.DataFrame, points_df: pl.DataFrame, tolerance_pct: float = 0.01
) -> float:
    """Verify points conservation between distributed and available points.

    Args:
        dist_df: Distribution DataFrame with points column
        points_df: Points DataFrame with totalPoints column
        tolerance_pct: Allowed percentage difference (default: 0.01%)

    Returns:
        Total distributed points

    Raises:
        AssertionError: If points difference exceeds tolerance
    """
    total_distributed = float(dist_df.select(pl.col("points").sum()).item())
    total_available = float(points_df.select(pl.col("totalPoints").sum()).item())
    points_diff = abs(total_distributed - total_available)
    points_diff_pct = (
        (points_diff / total_available) * 100 if total_available > 0 else 0
    )

    assert points_diff_pct < tolerance_pct, (
        f"Points conservation failed! Distributed: {total_distributed}, Available: {total_available}, Diff: {points_diff} ({points_diff_pct:.4f}%)"
    )
    logger.info(
        f"✅ Points conservation verified: {total_distributed:.2f} distributed vs {total_available:.2f} available (diff: {points_diff_pct:.6f}%)"
    )
    return total_distributed


def check_final_distribution(
    df: pl.DataFrame,
    expected_total: float,
    total_invariant: float,
    min_ratio: float,
    max_ratio: float,
    ratio_tolerance: float = 1e-10,
) -> None:
    """Validate final points distribution and ratio bounds.

    Args:
        df: Final distribution DataFrame with columns: wallet_address, points
        expected_total: Expected total points (from distribution step)
        total_invariant: Total hwhype_invariant from destructed data
        min_ratio: Minimum ratio from epoch data
        max_ratio: Maximum ratio from epoch data
        ratio_tolerance: Tolerance for floating-point comparison in ratio bounds (default: 1e-10)

    Raises:
        AssertionError: If validation fails
    """
    wallet_count = len(df)
    unique_wallet_count = df.select(pl.col("wallet_address").n_unique()).item()
    assert wallet_count == unique_wallet_count, (
        f"Found duplicates! Total: {wallet_count}, Unique: {unique_wallet_count}"
    )
    logger.info(f"✅ Final distribution: {wallet_count} unique wallets")

    # Check for negative points
    negative_points_count = df.filter(pl.col("points") < 0).select(pl.len()).item()
    assert negative_points_count == 0, (
        f"Found {negative_points_count} wallets with negative points"
    )
    logger.info("✅ All wallet points are non-negative")

    # Verify total matches
    final_total = float(df.select(pl.col("points").sum()).item())
    final_diff = abs(final_total - expected_total)
    assert final_diff < 0.01, (
        f"Aggregation mismatch! Final: {final_total}, Distributed: {expected_total}"
    )
    logger.info(
        f"✅ Final total verified: {final_total:.2f} points to {wallet_count} wallets"
    )

    # Calculate aggregated ratio and validate bounds
    logger.debug(f"total_invariant: {fmt_number(total_invariant)}")
    if total_invariant > 0:
        aggregated_ratio = final_total / total_invariant
        logger.info(
            f"Aggregated ratio from final distribution: {aggregated_ratio:.10f}"
        )

        # Use tolerance for floating-point comparison
        assert (
            (min_ratio - ratio_tolerance)
            <= aggregated_ratio
            <= (max_ratio + ratio_tolerance)
        ), (
            f"Aggregated ratio {aggregated_ratio:.10f} outside bounds "
            f"[{min_ratio:.10f}, {max_ratio:.10f}] (tolerance: {ratio_tolerance})"
        )
        logger.info(
            f"✅ Aggregated ratio within bounds [{min_ratio:.10f}, {max_ratio:.10f}]"
        )
    else:
        logger.warning("⚠️ Cannot calculate aggregated ratio: total_invariant is zero")


def run_all_checks_from_csv(
    output_dir: str,
    decimal_precision: int,
) -> None:
    """Run all sense checks on saved CSV files.

    This function can be used to validate pipeline results independently
    by loading data from CSV files.

    Args:
        output_dir: Directory containing CSV output files
        decimal_precision: Decimal precision for reading Decimal columns

    Raises:
        AssertionError: If any validation fails
    """
    logger.info("Running sense checks from CSV files...")

    # Load data
    points_df = pl.read_csv(f"{output_dir}/1_points.csv")
    pre_filter_df = pl.read_csv(f"{output_dir}/2a_pre_filter_hwhype.csv")
    post_filter_df = pl.read_csv(f"{output_dir}/2_latest.csv")
    destructed_df = pl.read_csv(f"{output_dir}/3_destructed.csv")
    ratio_df = pl.read_csv(f"{output_dir}/5_ratio.csv")
    dist_df = pl.read_csv(f"{output_dir}/6_distribution_historical.csv")
    final_df = pl.read_csv(f"{output_dir}/7_distribution.csv")

    # Run checks
    logger.info("\n=== Checking Points Data ===")
    check_points_data_integrity(points_df)

    logger.info("\n=== Checking Blacklist Filter ===")
    check_blacklist_filter_results(pre_filter_df, post_filter_df)

    logger.info("\n=== Checking Destructed Data ===")
    check_destructed_data(destructed_df)

    logger.info("\n=== Checking Ratio Calculation ===")
    check_ratio_calculation(ratio_df)
    min_ratio, max_ratio = get_ratio_bounds(ratio_df)

    logger.info("\n=== Checking Historical Distribution Ratios ===")
    check_historical_distribution_ratios(dist_df, min_ratio, max_ratio)

    logger.info("\n=== Checking Points Conservation ===")
    total_distributed = check_points_conservation(dist_df, points_df)

    logger.info("\n=== Checking Final Distribution ===")
    # Calculate total invariant from destructed data
    total_invariant = float(
        destructed_df.filter(
            pl.col("date").ge(HYPERLEND_S2_SNAPSHOT_DATE_START)
            & pl.col("date").le(HYPERLEND_S2_SNAPSHOT_DATE_END)
        )
        .select(pl.col("hwhype_invariant").sum())
        .item()
    )
    check_final_distribution(
        final_df, total_distributed, total_invariant, min_ratio, max_ratio
    )

    logger.info("\n✅ All sense checks passed!")


def main() -> None:
    """Run all sense checks on CSV files in the output directory."""
    logger.info(f"Running sense checks on CSV files in: {OUTPUT_DIR}")
    try:
        run_all_checks_from_csv(OUTPUT_DIR, DECIMAL_PRECISION)
        logger.success("✅ All sense checks passed!")
    except AssertionError as e:
        logger.error(f"❌ Sense check failed: {e}")
        sys.exit(1)
    except Exception as e:
        logger.exception(f"❌ Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
