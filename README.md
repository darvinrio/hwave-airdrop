# Hyperwave TGE

## Overview

This project calculates token distribution for the Hyperwave Token Generation Event (TGE) based on DeFi points, referrals, and community bonuses. The system processes data from multiple sources to determine final token allocations.

## Running

Install dependencies:

```sh
uv sync
```

Set up environment variables:

```sh
cp sample.env .env
# Edit .env and add your API keys
```

Run distribution calculation:

```sh
uv run main.py
```

Lint code:

```sh
uv run black .
```

## Distribution Rules

1. `13%` Airdropped to DeFi points + Bonuses
   1. DeFi points from Exposure - sourced from Sentio
   2. `5%` Bonus on own DeFi points for activating other's referral code
   3. `5%` Bonus on sum DeFi points from addresses using own referral code
   4. Community Boosts on own DeFi points, sourced from:
      1. [referral_boost.csv](sources/csv/referral_boost.csv) - communities using referral code
      2. [multiplier_sources](sources/csv/multiplier_sources) - communities using APIs or CSVs

2. `1%` Airdropped to top 100 users with highest sum of DeFi points from referred addresses
   1. Linear distribution based on referral performance

3. `2%` Airdropped to early adopters of hwHYPE, with continued holding
   1. Eligibility Criteria:
      1. Non-zero `hwhype_invariant` @ `HWHYPE_SNAPSHOT_DATE`
      2. `hwhype_invariant` after snapshot till TGE date is within `THRESHOLD` of snapshot amount
   2. Points
      1. Only points before `HWHYPE_SNAPSHOT_DATE` is eligible for a share of `2%` bonus

## Configuration

Key configuration options in `config.py`:

- `CACHE_DIR` - Directory for storing cached source data
- `REFRESH` - Force refresh of cached data (default: False)
- `REFRESH_COMMUNITY` - Force refresh of community data (default: False)
- `TOKEN_SUPPLY` - Total token supply for distribution (100 billion tokens)
- `COMMUNITY_SNAPSHOT_TIMESTAMP` - Snapshot time for community data (2025-08-29 00:00:00)
- `REFERRAL_COMMUNITY_NO_REFERRAL_BOOST` - Toggle referral boost for community members (default: True)
- `THRESHOLD` - HWHYPE bonus eligibility threshold (0.98 = 98% of snapshot value)
- `HWHYPE_SNAPSHOT_DATE` - Snapshot date for HWHYPE bonus eligibility (2025-08-11)

### Environment Variables

Required environment variables (set in `.env` file):

- `SENTIO_API_KEY` - API key for accessing Sentio endpoint data

## Todo

- ~~Add Blacklists~~
- ~~Fix Linear Distribution code~~
- ~~Fix Decimal Precision to a constant~~
- ~~Add Pendle 5% YT cut~~
- Pendle 5% cut, expand to all points and historical
- Pendle export
- Hwhype eligibility -> Update the date to the current date when running the script
- Convert to UTC timestamps
- Add Invariant Checking, Negative Checking
- Add Contracts and Integrations detection
- ~~Add Historical data~~

## Project Structure

### Core Files

- `main.py` - Main execution script that orchestrates the entire distribution calculation pipeline
- `config.py` - Configuration settings including cache directories, refresh flags, and token supply parameters

### Sources (`sources/`)

Contains data sources for the distribution calculation:

#### API Sources (`sources/api/`)

- `fetch_endpoint.py` - Generic API endpoint fetching utilities with retry logic
- `hyperscan_holders_endpoint.py` - Fetches token holder data for a given token address from Hyperscan API
- `referral_map_endpoint.py` - Retrieves referral mapping data from Engineering endpoint
- `sentio_endpoint.py` - Connects to Sentio endpoint for DeFi points data

#### CSV Sources (`sources/csv/`)

- `referral_boost.csv` - Community referral boost configurations
- `multiplier_sources/` - Individual community multiplier files:
  - `baldbros.csv` - Bald Brothers community data
  - `catbal.csv` - Catbal community data
  - `hlnames.csv` - HL Names community data
  - `liquians.csv` - Liquians community data
  - `liquidityland.csv` - Liquidity Land community data
  - `otties.csv` - Otties community data
  - `pips.csv` - Pips community data
  - `savethewhales.csv` - Save The Whales community data

### Calculation Logic (`calc/`)

Core calculation modules for distribution logic:

- `destruct.py` - Extracts and parses point data into their own columns from raw API responses
  - Supports both current snapshot and historical data processing
  - Historical mode preserves date information for time-series analysis
- `referral.py` - Calculates referral bonuses and rankings
- `community.py` - Applies community multipliers and bonuses
- `linear_distribute.py` - Handles linear distribution calculations

### Caching (`cache/`)

- `proxy.py` - Caching proxy for API calls to reduce external requests
  - Supports both latest snapshot and historical data endpoints
  - Automatically handles cache management for different data types
- `data/` - Cached API responses and processed data files (doesn't upload the data into git)

### Output (`output/`)

Generated files from the distribution calculation pipeline:
(Not uploaded to git)

- `1_latest.csv` - Combined latest holder data from all sources
- `2_referral_map.csv` - Processed referral mapping data
- `3_destructed.csv` - Parsed and structured point data
- `4_df_with_referrals.csv` - Data with referral calculations applied
- `4a_df_with_referrals_top_100.csv` - Top 100 referrers subset
- `5_df_with_community_bonus.csv` - Data with community bonuses applied
- `5a_community_bonus.csv` - Community bonus details
- `5b_community_bonus_agg.csv` - Aggregated community bonus data
- `6_final_wave.csv` - Final distribution amounts

### Analysis (`analysis/`)

Data analysis and visualization scripts:

#### Community Multiplier Analysis (`analysis/community_multiplier/`)

- `community_dist.py` - Generates community distribution statistics and charts
- `community_count.csv` - Community member counts
- `community_count_bar.html` - Interactive bar chart of community distributions
- `total_multiplier_df.csv` - Total multiplier calculations

#### Referral Analysis (`analysis/referral_top100/`)

- `top100_referral.py` - Analysis of top 100 referrers
- `top100_referral.csv` - Top 100 referrer data
- `linear_airdrop_top100_referrals.html` - Visualization of top referrer distribution

#### HWHYPE Bonus Analysis (`analysis/hwhype_bonus/`)

- Analysis of early adopters eligible for HWHYPE bonus based on continued holding
- Tracks wallets maintaining >= 98% of their August 11, 2025 snapshot balance
- Generates eligibility reports and holding pattern visualizations
- Utilizes historical data processing to track holding patterns over time

### Utilities (`utils/`)

- `checksum.py` - Address validation and checksumming utilities
- `sanitization.py` - Data sanitization and validation functions
