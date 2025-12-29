ENABLE_DEBUG = False
"""
set to True to enable debug logging
"""

CACHE_DIR = "cache/data"
"""
cache directory for storing source data
"""

REFRESH = False
"""
set to True to force refresh and fetch new data
"""

REFRESH_COMMUNITY = False
"""
set to True to refresh community data
"""

COMMUNITY_SNAPSHOT_TIMESTAMP = "2025-11-21 00:00:00"
"""
snapshot timestamp for the community data
"""

REFERRAL_COMMUNITY_NO_REFERRAL_BOOST = False
""" 
if true, 0.05 referral code boost will not be applied to referral based communities
if true, internally -> 0.05 multiplier is subtracted from referral based communities
"""

FLAG_SYBIL = True
"""
set to True to flag sybil addresses
"""

# final token supply
TOKEN_SUPPLY = 1_000_000_000
DEFI_ALLOCATION = 0.07 * TOKEN_SUPPLY
HWHYPE_BONUS_ALLOCATION = 0.005 * TOKEN_SUPPLY
HWUSD_BONUS_ALLOCATION = 0.005 * TOKEN_SUPPLY
REFERRAL_ALLOCATION = 0.01 * TOKEN_SUPPLY
"""
ref: https://docs.hyperwavefi.xyz/dao/season-2-points-program
- 7% of total token supply is allocated to DeFi positions
- 1% of total token supply is bonus wave points
- 0.5% of total token supply is allocated to hwHYPE x SavetheWhales campaign
"""

THRESHOLD = 0.98
"""
HWHYPE bonus eligibility threshold
set to 0.98 for the hwhype bonus
this means that if a wallet's hype_invariant is >= 98% of the snapshot hype_invariant, it is eligible
otherwise, it is not eligible
"""
HWHYPE_SNAPSHOT_DATE_START = "2025-08-29 00:00:00"
"""
start date for the hwhype bonus snapshot period
set to August 4, 2025
"""
HWHYPE_SNAPSHOT_DATE = "2025-08-29 00:00:00"
"""
snapshot date for the hwhype bonus
set to August 12, 2025
setting it to August 12, 2025 instead of August 11, 2025 7:00 UTC
as max granularity of the data is daily
"""
HWHYPE_END_SNAPSHOT_DATE = "2025-11-21 00:00:00"

DECIMAL_PRECISION = 6
"""
decimal precision for the token distribution calculations
"""

# PENDLE_YT_CUT = True
"""Pendle YT Cut configuration
set to True to apply Pendle YT Cut
"""
PENDLE_TREASURY_ADDRESS = "0xC328dFcD2C8450e2487a91daa9B75629075b7A43"
"""
PENDLE_TREASURY_ADDRESS is the address of the Pendle treasury multisig
"""

HWUSD_THRESHOLD = 0.95
"""
HWUSD bonus eligibility threshold
set to 0.98 for the hwusd bonus
this means that if a wallet's hwusd_invariant is >= 98% of the snapshot hwusd_invariant, it is eligible
otherwise, it is not eligible
"""
HWUSD_SNAPSHOT_DATE_START = "2025-10-10 00:00:00"
"""
start date for the hwusd bonus snapshot period
set to October 10, 2025
"""
HWUSD_SNAPSHOT_DATE = "2025-10-17 00:00:00"
"""
snapshot date for the hwusd bonus
set to October 17, 2025
setting it to October 17, 2025 instead of October 16, 2025 7:00 UTC
as max granularity of the data is daily
"""
HWUSD_END_SNAPSHOT_DATE = "2025-11-21 00:00:00"
