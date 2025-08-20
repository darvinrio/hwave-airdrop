# Export Data Column Definitions

This document describes the columns in the final distribution CSV file.

## Column Definitions

### Basic Information

- `wallet_address` -  Wallet address of the recipient
- `defi_wave` - Base DeFi points earned from Exposure activities (sourced from Sentio)

### Referral Data

- `referrer_address` - Wallet address of the user who referred this wallet (if any)
- `referral_code` - The referral code used by this wallet when signing up
- `own_referral_code` - The unique referral code belonging to this wallet
- `total_referred_wave` - Sum of DeFi points from all wallets that used this wallet's referral code
- `total_referred_count` - Number of wallets that used this wallet's referral code, and have non-zero points
- `referral_rank` - Ranking based on `total_referred_wave` (1 = highest referrer)

### Bonus Calculations

- `referral_bonus_wave` - 5% bonus on sum of DeFi points from referred addresses
- `referral_code_bonus_wave` - 5% bonus on own DeFi points for using a referral code
- `community_bonus_wave` - Additional bonus based on community multipliers

### Community Data

- `community_multiplier` - Multiplier applied from community participation
- `metadata_ids` - Comma-separated list of community IDs this wallet belongs to

### HWHYPE Bonus

- `hwhype_bonus_eligibility` - Boolean indicating if wallet is eligible for HWHYPE early adopter bonus
- `eligible_hype_invariant` - The hype_invariant amount used for eligibility calculation

### Final Amounts

- `total_wave` - Total wave points (sum of defi_wave + all bonuses)
- `defi_hwave_wei` - Final HWAVE token allocation in wei for DeFi points portion
- `hwhype_bonus_hwave_wei` - Final HWAVE token allocation in wei for HWHYPE bonus (if eligible)
- `referral_bonus_hwave_wei` - Final HWAVE token allocation in wei for top 100 referrer bonus (if applicable)

## Notes

- All HWAVE amounts are in wei (1 HWAVE = 10^18 wei)
- Wave points are intermediate calculations used to determine final token allocations
- Community multipliers are applied to the base defi_wave points
- HWHYPE bonus requires maintaining >= 98% of August 11, 2025 snapshot balance
