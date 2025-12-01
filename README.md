# Hyperwave `$HWAVE` S2

## 1. Overview

This project calculates token distribution for the Hyperwave S2 Airdrop based on DeFi points, referrals, and community bonuses. The system processes data from multiple sources to determine final token allocations.

## 2. Running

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
uv run s2_main.py
```

Lint code:

```sh
uv run black .
```

## 3. Distribution Rules

1. `7%` Airdropped to DeFi points
   1. DeFi points from Exposure - sourced from Sentio
   2. Protocol Addresses and Contracts blacklisted via [blacklist.csv](sources/csv/blacklist.csv)
   3. Jigsaw wallet address mapping resolves holding addresses to actual user wallets
   4. Pendle YT protocols have a 5% cut deducted from users and applied to Pendle Treasury.

2. Detected Sybil addresses ([sources](sources/csv/sybil)), will be ineligible for bonuses. i.e Points 5,6,7 above will be zeroed down. Sybil wallets will only earn allocation on DeFi points. Their contribution to their referrer address, referred wave amount will be also zeroed down. They will be ignored for 1% Bonus

3. `1%` Airdropped to bonuses earned on top of Defi Points
   1. Linear distribution based on Bonus Points
   2. `5%` Bonus on own DeFi points for activating other's referral code.
   3. `5%` Bonus on sum DeFi points from addresses using own referral code
   4. Community Boosts on own DeFi points, sourced from:
      1. [referral_boost.csv](sources/csv/referral_boost.csv) - communities using referral code
      2. [multiplier_sources](sources/csv/multiplier_sources) - communities using APIs or CSVs.

4. `0.5%` Airdropped to SaveTheWhales x hwHYPE mint campaign, with continued holding
   1. Eligibility Criteria:
      1. Must be part of [savethewhales_hwhype_campaign.csv](sources/csv/campaign/savethewhales_hwhype_campaign.csv)
      1. Total Scaled balance after snapshot till TGE date is within `THRESHOLD` of snapshot amount
         1. Total Scaled balance is calculated as `sum(latest_balance * scaling)`
      2. Non-zero Total Scaled Balance @ `HWHYPE_SNAPSHOT_DATE`
      3. Scaling

      ```json
         {"protocol_id": "hwhype_999", "scaling": 1},
         {"protocol_id": "pendlesy_hwhype_999", "scaling": 1},
         {"protocol_id": "pendlelp_hwhype_20261218_999", "scaling": 2.2},
         {"protocol_id": "pendlept_hwhype_20261218_999", "scaling": 1},
         {"protocol_id": "pendleyt_hwhype_20261218_999", "scaling": 0.1},
      ```
   2. Points
      1. All points are eligible for a share of `0.5%` bonus [needs review]

5. `Points` to `$HWAVE` conversions:
   1. Use Linear Distribution, TOKEN prorate to Points.
   2. Scale `Points` to `$HWAVE` wei, **ONLY ROUNDING DOWN**
   3. After first scaling, if there is excess wei `n`, distribute 1 wei to each of the top `n` addresses

6. Euler Compensation
   1. On 11th October, HLP gained around 10% resulting in hwHLP's share price increasing by 8.87%  (1.03815 to 1.139162)
   2. Users who borrowing hwHLP against other collateral's had their positions underwater, 
   3. A combination of low liquidity and high leverage prevented users from exiting their positions, resulting in liquidations and bad debt.
   4. The resulting Bad Debt was socialized, resulting in hwHLP suppliers receiving a share of the bad debt, their underlying assets dropped around 4.04% (1.004035 to 0.962993)
   5. In order to compensate the hwHLP suppliers, 
      1. snapshot was taken on block `23569865` for holders of Euler hwHLP token. 
      2. USD loss of each user was calculated as `balance * hwhlp_rate * (1.004035 - 0.962993)`
      3. The USD loss was converted to HWAVE at a rate of 0.002 USD per HWAVE (price on 21st Nov 2025, end of S2)
   6. Summary of distribution
      1. The USD loss of around $43,317.60 is to be distributed as HWAVE tokens price at 0.002 HWAVE per USD (price on 21st Nov 2025, end of S2).
      2. A total of `21658798.573500 HWAVE` (21.65M) is to be distributed to 44 addresses.

> **Warning**:
>
> - Use fixed 6 decimal precision floating point arithmetic to ensure consistency and reproducibility.
> - Check the floating point arithmetic overflows if:
>
> 1. Negative Excess WEI is calculation bug
> 2. Excess WEI will always be less than the number of addresses receiving distribution

## 4. Calculation Flow

1. Load points data.
2. Filter out blacklisted addresses.
3. Resolve Jigsaw Mapping (replace Holding Address to Owner addresses)
4. For each address aggregate the amount of `defi wave points`.
   1. Deduct 5% of YT points and add it to Pendle Treasury Address
   2. Prepare an Export of Pendle LP and YT points to share with Pendle Team
5. Append Referral data and for each referrer x referral code, calculate:
   1. sum of referred wave (sum of `defi wave points` of users referred)
   2. `referral bonus` (5% of referred wave above)
   3. referral rank based on referral_bonus
   4. `referral code bonus` (5% of self `defi wave points` for activating code)
6. Append Community bonus and for each wallet calculate:
   1. sum total of multiplier
   2. `community bonus` as multiplier % of `defi wave points`
7. Sum `defi wave points` -> `total wave`
   1. Linear Distribute 7% of Total Supply to `total wave`
8. Sum `referral bonus`, `referral code bonus` and `community bonus` -> `bonus wave`
   1. Linear Distribute 1% of Total Supply to `bonus wave`
9. Calculate SavetheWhale x hwHYPE bonus
   1. Follow eligibility criteria to generate eligible `bonus points` (based on points earned in the first week and if they are eligible)
   2. Linear Distribute 0.5% of Total supply to `bonus points`
10. `0.5%` Airdropped to early adopters of hwUSD, with continued holding
   1. Eligibility Criteria:
      1. Total Scaled balance **USD** after snapshot till S2 end date is within `HWUSD_THRESHOLD` of snapshot amount
         1. Total Scaled balance **USD** is calculated as `sum(latest_balance_usd * scaling)`
      2. Non-zero Total Scaled Balance **USD** @ `HWUSD_SNAPSHOT_DATE`
      3. Scaling
      ```json
        {"protocol_id": "hwusd_999", "scaling": 1},
        {"protocol_id": "hwusd_1", "scaling": 1},
        {"protocol_id": "hwusd_8453", "scaling": 1},
        {"protocol_id": "projectx_hwusd_usdt0_200_999", "scaling": 1},
      ```


## 5. Configuration

Key configuration options in `config.py`:

- `CACHE_DIR` - Directory for storing cached source data
- `REFRESH` - Force refresh of cached data (default: False)
- `REFRESH_COMMUNITY` - Force refresh of community data (default: False)
- `TOKEN_SUPPLY` - Total token supply for distribution (1 billion tokens)
- `COMMUNITY_SNAPSHOT_TIMESTAMP` - Snapshot time for community data (2025-08-29 00:00:00)
- `REFERRAL_COMMUNITY_NO_REFERRAL_BOOST` - Toggle referral boost for community members (default: True)
- `THRESHOLD` - HWHYPE bonus eligibility threshold (0.98 = 98% of snapshot value)
- `HWHYPE_SNAPSHOT_DATE` - Snapshot date for HWHYPE bonus eligibility (2025-08-11)
- `DECIMAL_PRECISION` - Decimal precision for token distribution calculations (default: 6)
- `PENDLE_TREASURY_ADDRESS` - Pendle treasury multisig address for YT cuts
- `ENABLE_DEBUG` - Enable debug logging (default: False)
- `HWUSD_THRESHOLD` - hwUSD bonus eligibility threshold (0.95 = 95% of snapshot value)
- `HWUSD_SNAPSHOT_DATE_START` - Start snapshot date for hwUSD bonus eligibility (2025-10-17)
- `HWUSD_SNAPSHOT_DATE` - Snapshot date for hwUSD bonus eligibility (2025-10-17)
- `HWUSD_END_SNAPSHOT_DATE` - End snapshot date for hwUSD bonus eligibility (2025-11-21)

### 6. Environment Variables

Required environment variables (set in `.env` file):

- `SENTIO_API_KEY` - API key for accessing Sentio endpoint data

## 7. Project Structure

### 7.1 Core Files

- `main.py` - Main execution script that orchestrates the entire distribution calculation pipeline
- `config.py` - Configuration settings including cache directories, refresh flags, and token supply parameters

### 7.2 Sources (`sources/`)

Contains data sources for the distribution calculation:

#### 7.2.1 API Sources

**Primary Endpoints:**

1. **Sentio API** - `https://endpoint.sentio.xyz/swell-network/`
   - `{source}/account_latest_endpoint` - Latest DeFi position snapshots for hwHYPE and hwHLP -> sources - ["hwhlp_999", "hwhype_999", "hwusd_999"]
   - `{source}_dash/endpoint_account_historical_staging` - Historical DeFi position data -> sources - ["hwhlp_999", "hwhype_999", "hwusd_999"]
   - `jigsaw_1_dash/holding_address_mapping` - Jigsaw wallet address mappings

2. **Hyperwave Referral API** - `https://referral-service-api.hyperwavefi.xyz/`
   - `api/v1/internal/referral/leaderboard/season1` - Referral mapping and leaderboard data

3. **Hyperscan API** - `https://www.hyperscan.com/api/v2/`
   - `tokens/{address}/holders` - Token holder data for specified contracts
   - Used for: Pips NFT (`0xbc4a26ba78ce05E8bCbF069Bbb87FB3E1dAC8DF8`), HL Names NFT (`0x1d9d87eBc14e71490bB87f1C39F65BDB979f3cb7`)

4. **Community APIs:** [IGNORE POST SNAPSHOT]
   - **Liquidity Land** - `https://api.liquidity.land/project/cmc8vw8gx0002rg0iagv528eh/activities.json`
   - **Odd Otties** - `https://server.oddotties.com/snapshot?contractAddress=0x43A9652E2B3cE8970e8d33d8C34252a59a6596Aa&excludeListed=false&toCSV=false`

**Helper Utilities (`sources/api/`):**

- `fetch_endpoint.py` - Generic API endpoint fetching utilities with retry logic
- `sentio_endpoint.py` - Sentio API client with pagination support for DeFi points and Jigsaw mappings
- `referral_map_endpoint.py` - Hyperwave referral API client with flattened response processing
- `hyperscan_holders_endpoint.py` - Hyperscan token holder API client with pagination support

#### 7.2.2 CSV Sources (`sources/csv/`)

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
  - `defiwhale_extra.csv` - Manual addition to DeFiWhales community, for those missing out the Referral IDs

### 7.3 Calculation Logic (`calc/`)

Core calculation modules for distribution logic:

- `destruct.py` - Extracts and parses point data into their own columns from raw API responses
  - Supports both current snapshot and historical data processing
  - Historical mode preserves date information for time-series analysis
  - Applies Pendle YT cut when enabled in configuration
- `referral.py` - Calculates referral bonuses and rankings
- `community.py` - Applies community multipliers and bonuses
- `linear_distribute.py` - Handles linear distribution calculations with high precision decimal arithmetic
- `pendle_cut.py` - Implements 5% cut on Pendle YT protocol points to treasury
- `filter.py` - Filters out blacklisted addresses from the distribution
- `jigsaw.py` - Resolves Jigsaw wallet address mappings from holding addresses to actual wallets
- `hwhype_eligible.py` - Determines HWHYPE bonus eligibility based on holding criteria
- `top100.py` - Calculates top 100 referrer bonuses

### 7.4 Caching (`cache/`)

- `proxy.py` - Caching proxy for API calls to reduce external requests
  - Supports both latest snapshot and historical data endpoints
  - Supports Jigsaw wallet address mapping data from Sentio
  - Automatically handles cache management for different data types
- `data/` - Cached API responses and processed data files (doesn't upload the data into git)

### 7.5 Output (`output/`)

Generated files from the distribution calculation pipeline:
(Not uploaded to git)

- `1_latest.csv` - Combined latest holder data from all sources (after jigsaw mapping)
- `1a_pre_filter_latest.csv` - Data before blacklist filtering
- `1b_filtered_data.csv` - Blacklisted addresses that were filtered out
- `1c_pre_jigsaw_latest.csv` - Data before jigsaw address mapping
- `1d_jigsaw_holding_addresses_entries.csv` - Entries that were affected by jigsaw mapping
- `2_referral_map.csv` - Processed referral mapping data
- `3_destructed.csv` - Parsed and structured point data
- `4_df_with_referrals.csv` - Data with referral calculations applied
- `4a_df_with_referrals_top_100.csv` - Top 100 referrers subset
- `5_df_with_community_bonus.csv` - Data with community bonuses applied
- `5a_community_bonus.csv` - Community bonus details
- `5b_community_bonus_agg.csv` - Aggregated community bonus data
- `6_final_defi_wave.csv` - Final wave calculations with all bonuses
- `7_final_with_hwhype_eligible.csv` - Data with HWHYPE eligibility
- `7a_hwhype_eligible.csv` - HWHYPE eligibility details
- `8_final_with_referral_bonus.csv` - Data with top 100 referral bonuses
- `8a_referral_bonus.csv` - Top 100 referral bonus details
- `9_final_distributed.csv` - Final token distribution in wei

### 7.6 Analysis (`analysis/`)

Data analysis and visualization scripts:

#### 7.6.1 Community Multiplier Analysis (`analysis/community_multiplier/`)

- `community_dist.py` - Generates community distribution statistics and charts
- `community_count.csv` - Community member counts
- `community_count_bar.html` - Interactive bar chart of community distributions
- `total_multiplier_df.csv` - Total multiplier calculations

#### 7.6.2 Referral Analysis (`analysis/referral_top100/`)

- `top100_referral.py` - Analysis of top 100 referrers
- `top100_referral.csv` - Top 100 referrer data
- `linear_airdrop_top100_referrals.html` - Visualization of top referrer distribution

#### 7.6.3 HWHYPE Bonus Analysis (`analysis/hwhype_bonus/`)

- Analysis of early adopters eligible for HWHYPE bonus based on continued holding
- Tracks wallets maintaining >= 98% of their August 11, 2025 snapshot balance
- Generates eligibility reports and holding pattern visualizations
- Utilizes historical data processing to track holding patterns over time

### 8. Export (`export/`)

Final distribution data for production use:

- `final_distributed_summary.csv` - Clean final distribution data with all calculated allocations
- `README.md` - Detailed documentation of all columns in the final distribution file

The export directory contains the finalized token distribution ready for deployment, with comprehensive documentation of each data field.

### 9. Utilities (`utils/`)

- `checksum.py` - Address validation and checksumming utilities
- `sanitization.py` - Data sanitization and validation functions
- `df_stats.py` - DataFrame statistics and logging utilities
- `millify.py` - Number formatting utilities for large values
