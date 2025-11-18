import polars as pl
from loguru import logger


def append_flat_bonuses(des_df: pl.DataFrame):

    # dewhales_df = pl.read_csv("sources/csv/flat_sources/dewhales.csv")
    # retweet_df = pl.read_csv("sources/csv/flat_sources/retweet_campaign.csv")
    # s2
    marketing_df = pl.read_csv("sources/csv/flat_sources/marketing.csv")
    
    concat_list = [
        # only for s1 
        # ("dewhales", dewhales_df),
        ("retweet", marketing_df),
    ]

    processed_concat_list = []
    for reason, df in concat_list:
        t_df = (
            df.select(["wallet_address", "defi_wave"])
            .rename({"defi_wave": "wave"})
            .with_columns(
                [
                    pl.col("wave").cast(pl.Decimal(None, 6)),
                    pl.lit(f"flat_bonus_{reason}").alias("protocol_id"),
                    # pl.lit(0).cast(pl.Decimal(None, 6)).alias("hype_invariant"),
                    # pl.lit(0).cast(pl.Decimal(None, 6)).alias("hwhlp_invariant"),
                ]
            )
        )
        processed_concat_list.append(t_df)

    flat_bonus_df = pl.concat(processed_concat_list, how="diagonal")
    flat_bonus_df.write_csv("output/3a_flat_bonus.csv")
    # logger.warning(flat_bonus_df.head(10))

    out_df = pl.concat([des_df, flat_bonus_df], how="diagonal")
    # logger.warning(out_df.head(10))
    return out_df
