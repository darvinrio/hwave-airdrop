# README for MODS

Aim of this Readme is to equip the Mods to handle questions related to the airdrop and different protocols.

## Wave Point Allocations

- ERC assets
  - Covers
    - Boring Vault assets
    - Pendle YT
    - Euler Collaterals (Vaults are ERC20s)
  - Receive points allocated on the Balance held by the user
- Pendle LPing
  - Wave points allocated only on the SY component of an LP.
  - eg: A User has LP Token balance of 2.
    - This LP token balance is backed by 1 SY token and 1 PT token.
    - The user gets only point value of 1 SY token.
- DEX Pools
  - The entire allocation balance receives points
  - eg: A User has LP Token balance of 2
    - This LP token balance is backed by 10 hwHLP and 10 USDT
    - The user gets allotted points on 10 hwHLP and 10 USDT
    - Usually the allotments are same (since pegged pairs)

## hwHYPE Eligibility

- Aim to reward long terms holders

## Top 100 Referral Bonus

- Aim to reward users bringing in quality referrals
- Penalties imposed:
  - If a user has only 1 or 2 referral, they are penalized their full bonus
  - If a user has less that 20 referral (which is 2x the median number of referrals of wallets)

## Sybil criteria

- Aim to filter our users attempting to game bonuses by splitting their allocations
- Only bonus points are affected, they still get their base defi allocation
- Will be a work in progress until TGE, as further detection of sybils will be used.

## FAQ

### Sybils

- How are sybils identified ?
  - Currently only directly interacting sybils are flagged.
  - Will update as we utilize more advance methodology
- Do sybils lose their allocation ?
  - They only lose their bonuses, they still get their allocation for the capital they risked and points earnt.

### Top 100

- How was 2 referral minimum threshold determined ?
  - This was done to reduce impact of heavy wallets gaming the leaderboard.
  - Two parameters taken into consideration - YT contribution to referred wave, Ratio between Earned wave and Referred Wave
  - YT contribution to referred wave - measures the quality of users brought in - Higher the ratio, lower the quality of users brought in.
  - Ratio between Earned wave and Referred Wave - measures indulgence of the referrer to risk their own funds - Lower the ratio, lower the quality of the user itself. Also cases where this is zero, its most likely a scenario where the bonus is being gamed
  - Adjusting these parameters eliminated 90% of the wallets with 2 or less referrals. To maintain reproducibility and simplicity, this was simplified to minimum 2 referrals.
- How was 20 referral count threshold determined ?
  - This was done to ensure reward who brought in more number of users.
  - 20 Referral count was determined as 2x of average of referred wallet counts of Top 100 wallets
- How are addresses below 20 count threshold penalized ?
  - For accounts below 20 count threshold, for every 1 account less, 2.5% of their referred wave is deducted. so in worst case, a wallet with 3 referred wallets would have their referred wave slashed by ~43%
- How was 40M point cap determined for Top 100 referral bonus ?
  - This was done to reduce Top heavyness of the distribution
  - 40M point cap were determined as 2x of median referred wave of Top 75 wallets
- Would my wallet receive both count and point cap ?
  - Only when post count deduction, the referred wave is above 40M.