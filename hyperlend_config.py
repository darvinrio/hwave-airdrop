HWHYPE_VAULT_ADDRESS = "0x4DE03cA1F02591B717495cfA19913aD56a2f5858"
"""
hwHYPE vault address
"""

ENABLE_DEBUG = True
"""
set to True to enable debug logging
"""

CACHE_DIR = "cache/data"
"""
cache directory for storing source data
"""

OUTPUT_DIR = "output/hyperlend"
"""
output directory for storing intermediate data
"""

REFRESH = False
"""
set to True to force refresh and fetch new data
"""

FLAG_SYBIL = False
"""
set to True to flag sybil addresses
"""

DECIMAL_PRECISION = 10
"""
decimal precision for the token distribution calculations
"""

HYPERLEND_S2_SNAPSHOT_DATE_START = "2025-10-22 12:00:00"
"""
start date for the hyperlend S2 snapshot period
set to Oct 22, 2025, 12 PM
(block 17162722)
"""

HYPERLEND_S2_SNAPSHOT_DATE_END = "2026-01-19 20:00:00"
"""
end date for the hyperlend S2 snapshot period
set to Jan 19, 2026, 8 PM 
(block 25000000 - which is at 5:33 PM)
"""

S2_POINTS = 418787.316
"""
Hyperlend S2 points
no epoch breakdown
"""
