#!/usr/bin/env python3
"""
CSV Comparison Test Runner

Compares the current final_distributed_summary.csv with the backup version
to identify differences in allocations, sybil status, and other key metrics.

Usage: python tests/export/compare_csv.py
"""

from test_csv_comparison import main

if __name__ == "__main__":
    main()
