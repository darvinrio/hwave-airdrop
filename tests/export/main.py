#!/usr/bin/env python3
"""
Simple test runner for export tests.

Runs validation tests for export data using dual implementations:
- Polars with pl.Decimal(38,0) for large integers and pl.Decimal(None, 6) for floating point  
- Python native int and float operations

This ensures numerical consistency between implementations used in main.py.

Usage: python tests/export/main.py
"""

from test_export import main

if __name__ == "__main__":
    main()
