#!/usr/bin/env python3

"""
CSV Sanitization Module for API Data

Prevents CSV injection attacks by sanitizing data before writing to CSV files.
"""

import re
import sys
import argparse
import polars as pl
from typing import Union, List, Any, Dict
from pathlib import Path
from loguru import logger


class CSVSanitizer:
    """Comprehensive CSV sanitization to prevent injection attacks."""

    # Dangerous characters that can trigger formula execution
    DANGEROUS_CHARS = ("=", "+", "-", "@", "\t", "\r", "\n")

    # Patterns that could be malicious
    SUSPICIOUS_PATTERNS = [
        r"^=.*\|.*!",  # Excel DDE patterns
        r"^=.*cmd.*",  # Command execution
        r"^=.*powershell.*",  # PowerShell execution
        r"^=.*system.*",  # System calls
        r"^=.*exec.*",  # Execute functions
        r"^=.*shell.*",  # Shell commands
    ]

    def __init__(self, strict_mode: bool = False):
        """
        Initialize sanitizer.

        Args:
        strict_mode: If True, removes dangerous content entirely.
        If False, escapes it to preserve data while preventing execution.
        """
        self.strict_mode = strict_mode
        self.compiled_patterns = [
            re.compile(pattern, re.IGNORECASE) for pattern in self.SUSPICIOUS_PATTERNS
        ]

    def sanitize_field(self, field: Any) -> str:
        """
        Sanitize a single field for CSV safety.

        Args:
        field: The field to sanitize (any type, will be converted to string)

        Returns:
        Sanitized string safe for CSV export
        """
        if field is None:
            return ""

        # Convert to string
        field_str = str(field).strip()
        if not field_str:
            return ""

        # Check for suspicious patterns
        if self._is_suspicious(field_str):
            if self.strict_mode:
                logger.warning(
                    f"Suspicious pattern detected and removed: {field_str[:50]}..."
                )
                return "[SUSPICIOUS_CONTENT_REMOVED]"
            else:
                logger.warning(
                    f"Suspicious pattern detected and escaped: {field_str[:50]}..."
                )

        # Handle dangerous starting characters
        if field_str.startswith(self.DANGEROUS_CHARS):
            if self.strict_mode:
                # Remove the dangerous character
                field_str = field_str[1:]
                logger.debug(f"Dangerous character removed from field")
            else:
                # Escape by prepending single quote
                field_str = "'" + field_str
                logger.debug(f"Dangerous character escaped with single quote")

        # Escape internal quotes and handle newlines
        field_str = self._escape_internal_quotes(field_str)
        field_str = self._handle_newlines(field_str)

        return field_str

    def _is_suspicious(self, field_str: str) -> bool:
        """Check if field contains suspicious patterns."""
        return any(pattern.search(field_str) for pattern in self.compiled_patterns)

    def _escape_internal_quotes(self, field_str: str) -> str:
        """Escape internal double quotes by doubling them."""
        return field_str.replace('"', '""')

    def _handle_newlines(self, field_str: str) -> str:
        """Handle newlines in field data."""
        # Replace problematic newlines with spaces
        return field_str.replace("\r\n", " ").replace("\r", " ").replace("\n", " ")

    def sanitize_dataframe(self, df: pl.DataFrame) -> pl.DataFrame:
        """
        Sanitize all fields in a DataFrame.

        Args:
        df: DataFrame to sanitize

        Returns:
        Sanitized DataFrame
        """
        if df.is_empty():
            return df

        # Collect expressions for all columns in a single with_columns call
        exprs = [
            pl.col(column).map_elements(self.sanitize_field, return_dtype=pl.String)
            for column in df.columns
        ]

        sanitized_df = df.with_columns(exprs)

        # logger.info(f"Sanitized DataFrame with {len(sanitized_df)} rows and {len(sanitized_df.columns)} columns")

        return sanitized_df

    def sanitize_csv_file(
        self, input_path: Union[str, Path], output_path: Union[str, Path] = None
    ) -> None:
        """
        Sanitize an existing CSV file.

        Args:
        input_path: Path to input CSV file
        output_path: Path to output sanitized CSV file (defaults to input_path if None)
        """
        input_path = Path(input_path)
        output_path = Path(output_path) if output_path else input_path

        if not input_path.exists():
            raise FileNotFoundError(f"Input file not found: {input_path}")

        try:
            # Read CSV
            df = pl.read_csv(input_path)
            logger.info(f"Read {len(df)} rows from {input_path}")

            # Sanitize
            sanitized_df = self.sanitize_dataframe(df)

            # Write sanitized CSV
            sanitized_df.write_csv(output_path, quote_style="always")
            logger.info(f"Sanitized CSV written to {output_path}")

        except Exception as e:
            logger.error(f"Error sanitizing CSV file: {e}")
            raise

    def validate_sanitization(self, df: pl.DataFrame) -> Dict[str, Any]:
        """
        Validate that sanitization was effective.

        Args:
        df: DataFrame to validate

        Returns:
        Dictionary with validation results
        """
        if df.is_empty():
            return {
                "total_fields": 0,
                "issues_found": 0,
                "issues": [],
                "is_safe": True,
            }

        issues = []
        total_fields = df.width * len(df)

        # Add row index for reference
        df_with_idx = df.with_row_index("row_index")

        for column in df.columns:
            col_expr = pl.col(column).cast(pl.String).fill_null("")

            # Check for dangerous starting characters
            dangerous_start = df_with_idx.filter(
                col_expr.str.starts_with(pl.lit(self.DANGEROUS_CHARS))
            ).select(
                [
                    "row_index",
                    pl.lit(column).alias("column"),
                    pl.lit("dangerous_start_char").alias("issue"),
                    col_expr.str.slice(0, 50).alias("value"),
                ]
            )

            # Check for suspicious patterns (apply to each row via map_elements)
            suspicious = df_with_idx.filter(
                col_expr.map_elements(self._is_suspicious, return_dtype=pl.Boolean)
            ).select(
                [
                    "row_index",
                    pl.lit(column).alias("column"),
                    pl.lit("suspicious_pattern").alias("issue"),
                    col_expr.str.slice(0, 50).alias("value"),
                ]
            )

            # Collect issues
            if not dangerous_start.is_empty():
                issues.extend(dangerous_start.to_dicts())
            if not suspicious.is_empty():
                issues.extend(suspicious.to_dicts())

        return {
            "total_fields": total_fields,
            "issues_found": len(issues),
            "issues": issues,
            "is_safe": len(issues) == 0,
        }


def create_cli():
    """Create command-line interface for sanitization."""
    parser = argparse.ArgumentParser(
        description="CSV Sanitization Tool for API Data",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
# Sanitize a single CSV file
python sanitization.py sanitize input.csv -o output.csv

# Sanitize in strict mode (removes dangerous content)
python sanitization.py sanitize input.csv --strict

# Validate a CSV file for injection risks
python sanitization.py validate input.csv

# Sanitize all CSV files in a directory
python sanitization.py batch-sanitize /path/to/csv/files/
""",
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Sanitize command
    sanitize_parser = subparsers.add_parser("sanitize", help="Sanitize a CSV file")
    sanitize_parser.add_argument("input_file", help="Input CSV file path")
    sanitize_parser.add_argument(
        "-o", "--output", help="Output file path (default: overwrites input)"
    )
    sanitize_parser.add_argument(
        "--strict",
        action="store_true",
        help="Use strict mode (removes dangerous content)",
    )

    # Validate command
    validate_parser = subparsers.add_parser(
        "validate", help="Validate CSV file for injection risks"
    )
    validate_parser.add_argument("input_file", help="Input CSV file path")

    # Batch sanitize command
    batch_parser = subparsers.add_parser(
        "batch-sanitize", help="Sanitize all CSV files in a directory"
    )
    batch_parser.add_argument("directory", help="Directory containing CSV files")
    batch_parser.add_argument(
        "--strict",
        action="store_true",
        help="Use strict mode (removes dangerous content)",
    )
    batch_parser.add_argument(
        "--backup", action="store_true", help="Create backup files before sanitizing"
    )

    return parser


def main():
    """Main CLI entry point."""
    parser = create_cli()
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    try:
        if args.command == "sanitize":
            sanitizer = CSVSanitizer(strict_mode=args.strict)
            sanitizer.sanitize_csv_file(args.input_file, args.output)
            print(f"✅ Successfully sanitized {args.input_file}")

        elif args.command == "validate":
            sanitizer = CSVSanitizer()
            df = pl.read_csv(args.input_file)
            results = sanitizer.validate_sanitization(df)
            print(f"📊 Validation Results for {args.input_file}")
            print(f"Total fields: {results['total_fields']}")
            print(f"Issues found: {results['issues_found']}")
            print(f"Status: {'✅ SAFE' if results['is_safe'] else '⚠️ UNSAFE'}")
            if results["issues"]:
                print("\n🚨 Issues found:")
                for issue in results["issues"][:10]:  # Show first 10 issues
                    print(
                        f" Row {issue['row_index']}, Column '{issue['column']}': {issue['issue']}"
                    )
                    print(f" Value: {issue['value']}")
                if len(results["issues"]) > 10:
                    print(f" ... and {len(results['issues']) - 10} more issues")

        elif args.command == "batch-sanitize":
            directory = Path(args.directory)
            if not directory.exists():
                print(f"❌ Directory not found: {directory}")
                return

            sanitizer = CSVSanitizer(strict_mode=args.strict)
            csv_files = list(directory.glob("*.csv"))
            if not csv_files:
                print(f"❌ No CSV files found in {directory}")
                return

            print(f"🔄 Processing {len(csv_files)} CSV files...")
            for csv_file in csv_files:
                try:
                    if args.backup:
                        backup_path = csv_file.with_suffix(".csv.backup")
                        csv_file.rename(backup_path)
                        print(f"📋 Backup created: {backup_path}")

                    sanitizer.sanitize_csv_file(csv_file)
                    print(f"✅ Sanitized: {csv_file.name}")
                except Exception as e:
                    print(f"❌ Error processing {csv_file.name}: {e}")

            print(f"🎉 Batch sanitization completed!")

    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
