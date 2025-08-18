from loguru import logger
import polars as pl

def destruct_points(df: pl.DataFrame) -> pl.DataFrame:
    des_df = df.with_columns([
        # Extract hype_invariant points
        pl.col('points')
        .str.extract(r'"point_id":"hype_invariant","points":"([^"]*)"')
        .cast(pl.Float64, strict=False)
        .fill_null(0.0)
        .alias('hype_invariant'),
        
        # Extract hwhlp invariant points
        pl.col('points')
        .str.extract(r'"point_id":"invariant","points":"([^"]*)"')
        .cast(pl.Float64, strict=False)
        .fill_null(0.0)
        .alias('hwhlp_invariant'),
        
        # Extract wave points
        pl.col('points')
        .str.extract(r'"point_id":"wave","points":"([^"]*)"')
        .cast(pl.Float64, strict=False)
        .fill_null(0.0)
        .alias('wave')
    ]).drop('points')
    
    des_df = des_df.select([
        "wallet_address",
        "base_asset",
        "protocol_id",
        "sub_protocol_id",
        "hype_invariant",
        "hwhlp_invariant",
        "wave"
    ])
    
    return des_df