# Hyperwave TGE

## Running

install dependancies:

```sh
uv sync
```

run dist:

```sh
uv run main.py
```

lint:

```sh
uv run black .
```

## Todo

* Add Blacklists
* Add Invariant Checking
* Add Contracts Detecting
* Add Historical data

## Rules

1. `13%` Airdropped to DeFi points + Bonuses
   1. DeFi points from Exposure - sourced from Sentio
   2. `5%` Bonus on own DeFi points for activating other's ***HyperFren*** code
   3. `5%` Bonus on sum DeFi points from addresses using own referral code
   4. Community Boosts on own DeFi points, sourced from:
      1. [referral_boost.csv](sources/csv/referral_boost.csv) - communities using referral code
      2. [multiplier_sources](sources/csv/multiplier_sources) - communities using apis or csvs
2. `1%` Airdropped to top 100 users with highest sum of DeFi point from referred address
   1. Todo -> Distribution logic
3. `2%` Airdropped to early adopters of hwHYPE, with continued holding
   1. Todo -> Define `continued holding`