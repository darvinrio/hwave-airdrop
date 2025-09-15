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

# FAQ

- How are sybils identified ?
  - Currently only directly interacting sybils are flagged.
  - Will update as we utilize more advance methodology
- How was 40M point cap determined for Top 100 referral bonus ?
  - 40M point cap were determined as 2x of median referred wave of Top 75 wallets
  - This was done to reduce Top heavyness of the distribution
- How was 20 referral count threshold determined ?
  - 20 Referral count was determined as 2x of average of referred wallet counts of Top 100 wallets
  - This was done to ensure reward who brought in more quality users
- How was 2 wallet minimum determined ?