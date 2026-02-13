import polars as pl

HWAVE_CLAIMS_OUTPUT_SCHEMA = pl.Schema(
    {
        "account": pl.String,
        "amount": pl.Decimal(None, 0),
        "evt_block_time": pl.Datetime("ms"),
        "evt_tx_hash": pl.String,
    }
)

S2_AIRDROP_SCHEMA = pl.Schema(
    {
        "wallet_address": pl.String,
        "s1_hwave": pl.Decimal(None, 0),
        "s2_hwave": pl.Decimal(None, 0),
        "euler_compensation": pl.Decimal(None, 0),
        "s1_test": pl.Decimal(None, 0),
        "s2_test": pl.Decimal(None, 0),
        "total_hwave_wei": pl.Decimal(None, 0),
        "frontend_total_hwave_wei": pl.Decimal(None, 0),
    }
)

CLAIMERS_LAST_ACTIVE_SCHEMA = pl.Schema(
    {
        "account": pl.String,
        "total_hwave_wei": pl.Decimal(None, 0),
        "total_claimed_amount": pl.Decimal(None, 0),
        "last_claim_time": pl.Datetime("ms"),
        "pending_claim_amount": pl.Decimal(None, 0),
        "pending_claim_amount_hwave": pl.Float64,
        "hyperevm_last_tx_time": pl.Datetime("ms"),
        "hyperevm_last_tx_hash": pl.String,
        "hyperevm_txs_count": pl.UInt32,
        "ethereum_last_tx_time": pl.Datetime("ms"),
        "ethereum_last_tx_hash": pl.String,
        "ethereum_txs_count": pl.UInt32,
    }
)
