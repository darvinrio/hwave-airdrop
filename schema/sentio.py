import polars as pl

BALANCE_BREAKDOWN_LIST_STRUCT = pl.List(
    pl.Struct(
        [
            pl.Field("token", pl.String),
            pl.Field("symbol", pl.String),
            pl.Field("native", pl.String),
            pl.Field("usd", pl.String),
        ]
    )
)
"""
Model of the balance breakdown list
"""

POINT_LIST_STRUCT = pl.List(
    pl.Struct([pl.Field("point_id", pl.String), pl.Field("points", pl.String)])
)
"""
Model of the point list
"""
