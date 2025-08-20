import datetime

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

COMMUNITY_SNAPSHOT_TIMESTAMP = "2025-08-29 00:00:00"
"""
snapshot timestamp for the community data
"""

REFERRAL_COMMUNITY_NO_REFERRAL_BOOST = True
""" 
if true, 0.05 referral code boost will not be applied to referral based communities
if true, internally -> 0.05 multiplier is subtracted from referral based communities
"""

# final token supply
TOKEN_SUPPLY = 100_000_000_000

THRESHOLD = 0.98
"""
HWHYPE bonus eligibility threshold
set to 0.98 for the hwhype bonus
this means that if a wallet's hype_invariant is >= 98% of the snapshot hype_invariant, it is eligible
otherwise, it is not eligible
"""

HWHYPE_SNAPSHOT_DATE = datetime.datetime.strptime("2025-08-11", "%Y-%m-%d")
"""
snapshot date for the hwhype bonus
set to August 12, 2025
setting it to August 12, 2025 instead of August 11, 2025 7:00 UTC
as max granularity of the data is daily
"""
