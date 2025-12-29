# Export Data Column Definitions

This document describes the columns in the
1. final distribution CSV file (`final_distributed_summary.csv`), 
2. Combined distribution file (`combined_distributed_summary.csv`)

**Last Updated:** December 3, 2025  
**Total Token Supply:** 1,000,000,000 HWAVE  

**Distribution Allocations:**

- 7% (70,000,000 HWAVE) - DeFi points
- 1% (10,000,000 HWAVE) - Community and Referral bonuses
- 0.5% (5,000,000 HWAVE) - hwHYPE x saveTheWhales campaign
- 0.5% (5,000,000 HWAVE) - hwUSD early Adopter bonus

## Column Definitions

### Basic Information

- `wallet_address` - Wallet address of the recipient (checksummed Ethereum address)
- `defi_wave` - Base DeFi points earned from Exposure activities (sourced from Sentio API)

### Referral Data

- `referrer_address` - Wallet address of the user who referred this wallet (null if no referrer)
- `referral_code` - The referral code used by this wallet when signing up (null if none used)
- `own_referral_code` - The unique referral code belonging to this wallet
- `total_referred_wave` - Sum of DeFi points from all wallets that used this wallet's referral code
- `total_referred_count` - Number of wallets that used this wallet's referral code, and have non-zero points
- `referral_rank` - Ranking based on `total_referred_wave` (1 = highest referrer)

### Bonus Calculations

- `referral_bonus_wave` - 5% bonus on sum of DeFi points from referred addresses
- `referral_code_bonus_wave` - 5% bonus on own DeFi points for using a referral code
- `community_bonus_wave` - Additional bonus based on community multipliers

### Community Data

- `community_multiplier` - Multiplier applied from community participation (0.0 if no community membership)
- `metadata_ids` - Comma-separated list of community IDs this wallet belongs to (empty if no communities)

### HWHYPE Bonus

- `hwhype_bonus_eligibility` - Boolean indicating if wallet is eligible for HWHYPE early adopter bonus
- `eligible_hype_invariant` - The hype_invariant amount used for eligibility calculation

### Final Amounts

- `total_wave` - Total wave points (sum of defi_wave + all bonuses)
- `defi_hwave_wei` - Final HWAVE token allocation in wei for DeFi points portion (13% allocation)
- `hwhype_bonus_hwave_wei` - Final HWAVE token allocation in wei for HWHYPE bonus (if eligible, 2% allocation)
- `referral_bonus_hwave_wei` - Final HWAVE token allocation in wei for top 100 referrer bonus (if applicable, 1% allocation)
- `total_hwave_wei` - **NEW**: Total HWAVE token allocation in wei (sum of all three allocation types)

## Notes

- All HWAVE amounts are in wei (1 HWAVE = 10^18 wei)
- Wave points are intermediate calculations used to determine final token allocations
- Community multipliers are applied to the base defi_wave points
- HWHYPE bonus requires maintaining >= 98% of August 11, 2025 snapshot balance
- **NEW**: Fixed-precision decimal arithmetic is used throughout calculations to ensure accuracy
- **NEW**: Pendle YT protocols have a 5% cut applied to treasury before distribution
- **NEW**: Blacklisted addresses are filtered out before final distribution
- **NEW**: All calculations use 6-decimal precision for intermediate computations

## Recent Updates (August 2025)

- **Precision Improvements**: Switched from float64 to decimal arithmetic for accurate calculations
- **Pendle Integration**: Added 5% treasury cut for Pendle YT protocol points
- **Enhanced Logging**: Comprehensive statistics and logging throughout the pipeline
- **Blacklist Support**: System to exclude specific addresses from distribution
- **Total Column**: Added `total_hwave_wei` column for complete allocation summary
- **Export Pipeline**: Dedicated export directory with production-ready distribution data
