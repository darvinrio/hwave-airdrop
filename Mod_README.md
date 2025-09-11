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

- Aim to 