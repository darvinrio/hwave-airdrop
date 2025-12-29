from calc.filter import filter_zero_point_protocols
from loguru import logger
import polars as pl

from calc.flat_bonus import append_flat_bonuses
from calc.pendle import export_pendle_csv, process_pendle_yt_cut
from calc.sybil import label_sybil_addresses
from calc.sybil import label_sybil_addresses_lazy
from hyperlend_config import DECIMAL_PRECISION


DEFAULT_SELECT_COLUMNS = [
    "wallet_address",
    "base_asset",
    "protocol_id",
    "sub_protocol_id",
    "hwhype_invariant",
    "hwusd_invariant",
    "hwhlp_invariant",
    "wave",
    "is_sybil",
    "sybil_reason",
]
DEFAULT_GROUP_BY_COLUMNS = ["wallet_address", "is_sybil", "sybil_reason"]


def destruct_points_lazy(
    df: pl.LazyFrame,
    historical: bool = False,
    protocol: bool = False,
    label_sybil: bool = False,
    export_pendle: bool = False,
    filter_zero_points: bool = False,
) -> pl.LazyFrame:
    """
    Destructs the points in the DataFrame into separate columns for each point type.
    This function extracts specific point types from the 'points' column and creates
    new columns for each type, summing them up by 'wallet_address'.
    Args:
        df (pl.DataFrame): Input DataFrame containing points data.
        historical (bool): If True, includes 'date' in the output DataFrame.
        protocol (bool): If True, includes 'protocol_id' in the output DataFrame.
        pendle_yt_override (bool): If True, overrides config Pendle YT cut processing.

    Returns:
        pl.DataFrame: DataFrame with destructed points.
    """
    des_df = df.with_columns(
        [
            # Extract hype_invariant points
            pl.col("points")
            .str.extract(r'"point_id":"hype_invariant","points":"([^"]*)"')
            .cast(pl.Decimal(None, DECIMAL_PRECISION))
            .fill_null(0.0)
            .alias("hwhype_invariant"),
            # Extract hwhlp invariant points
            pl.col("points")
            .str.extract(r'"point_id":"invariant","points":"([^"]*)"')
            .cast(pl.Decimal(None, DECIMAL_PRECISION))
            .fill_null(0.0)
            .alias("hwhlp_invariant"),
            # Extract hwusd invariant points
            pl.col("points")
            .str.extract(r'"point_id":"hwusd_invariant","points":"([^"]*)"')
            .cast(pl.Decimal(None, DECIMAL_PRECISION))
            .fill_null(0.0)
            .alias("hwusd_invariant"),
            # Extract wave points
            # pl.col("points")
            # .str.extract(r'"point_id":"wave","points":"([^"]*)"')
            # .cast(pl.Decimal(None, DECIMAL_PRECISION))
            # .fill_null(0.0)
            # .alias("wave"),
            # # # # # # # # # # # # #
            # Extract wave s2 points
            pl.col("points")
            .str.extract(r'"point_id":"wave_s2","points":"([^"]*)"')
            .cast(pl.Decimal(None, DECIMAL_PRECISION))
            .fill_null(0.0)
            .alias("wave"),
        ]
    ).drop("points")

    select_columns = DEFAULT_SELECT_COLUMNS.copy()
    group_by_columns = DEFAULT_GROUP_BY_COLUMNS.copy()

    if filter_zero_points:
        des_df = filter_zero_point_protocols(des_df)

    if label_sybil:
        # label sybil addresses
        des_df = label_sybil_addresses_lazy(des_df)
    else:
        select_columns.remove("is_sybil")
        select_columns.remove("sybil_reason")
        group_by_columns.remove("is_sybil")
        group_by_columns.remove("sybil_reason")
    if historical:
        select_columns.append("date")
        group_by_columns.append("date")
    if protocol:
        # select_columns.append("protocol_id")
        group_by_columns.append("protocol_id")

    des_df = des_df.select(select_columns)
    des_df = des_df.group_by(group_by_columns).agg(
        [
            pl.col("hwhype_invariant").sum().alias("hwhype_invariant"),
        ]
    )

    return des_df


def destruct_points(
    df: pl.DataFrame,
    historical: bool = False,
    protocol: bool = False,
    export_pendle: bool = False,
) -> pl.DataFrame:
    """
    Destructs the points in the DataFrame into separate columns for each point type.
    This function extracts specific point types from the 'points' column and creates
    new columns for each type, summing them up by 'wallet_address'.
    Args:
        df (pl.DataFrame): Input DataFrame containing points data.
        historical (bool): If True, includes 'date' in the output DataFrame.
        protocol (bool): If True, includes 'protocol_id' in the output DataFrame.
        pendle_yt_override (bool): If True, overrides config Pendle YT cut processing.

    Returns:
        pl.DataFrame: DataFrame with destructed points.
    """
    des_df = df.with_columns(
        [
            # Extract hype_invariant points
            pl.col("points")
            .str.extract(r'"point_id":"hype_invariant","points":"([^"]*)"')
            .cast(pl.Decimal(None, DECIMAL_PRECISION))
            .fill_null(0.0)
            .alias("hwhype_invariant"),
            # Extract hwhlp invariant points
            pl.col("points")
            .str.extract(r'"point_id":"invariant","points":"([^"]*)"')
            .cast(pl.Decimal(None, DECIMAL_PRECISION))
            .fill_null(0.0)
            .alias("hwhlp_invariant"),
            # Extract hwusd invariant points
            pl.col("points")
            .str.extract(r'"point_id":"hwusd_invariant","points":"([^"]*)"')
            .cast(pl.Decimal(None, DECIMAL_PRECISION))
            .fill_null(0.0)
            .alias("hwusd_invariant"),
            # Extract wave points
            # pl.col("points")
            # .str.extract(r'"point_id":"wave","points":"([^"]*)"')
            # .cast(pl.Decimal(None, DECIMAL_PRECISION))
            # .fill_null(0.0)
            # .alias("wave"),
            # # # # # # # # # # # # #
            # Extract wave s2 points
            pl.col("points")
            .str.extract(r'"point_id":"wave_s2","points":"([^"]*)"')
            .cast(pl.Decimal(None, DECIMAL_PRECISION))
            .fill_null(0.0)
            .alias("wave"),
        ]
    ).drop("points")

    # add manual flat bonuses
    des_df = append_flat_bonuses(des_df)

    # label sybil addresses
    des_df = label_sybil_addresses(des_df)

    select_columns = DEFAULT_SELECT_COLUMNS.copy()
    group_by_columns = DEFAULT_GROUP_BY_COLUMNS.copy()
    if historical:
        select_columns.append("date")
        group_by_columns.append("date")
    if protocol:
        # select_columns.append("protocol_id")
        group_by_columns.append("protocol_id")

    des_df = des_df.select(select_columns)
    if export_pendle:
        # export pendle points
        export_pendle_csv(des_df)

    # include 5% treasury cut for pendle
    des_df = process_pendle_yt_cut(des_df)

    # group by wallet_address and sum the points to remove protocol and sub_protocol
    des_df = des_df.group_by(group_by_columns).agg(
        [
            pl.col("hwhype_invariant").sum().alias("hwhype_invariant"),
            pl.col("hwusd_invariant").sum().alias("hwusd_invariant"),
            pl.col("hwhlp_invariant").sum().alias("hwhlp_invariant"),
            pl.col("yt_wave").sum().alias("yt_defi_wave"),
            pl.col("wave").sum().alias("defi_wave"),
            (
                pl.when(
                    pl.col("is_sybil")
                    | pl.col("protocol_id").str.starts_with("flat_bonus_")
                )
                .then(pl.lit(0).cast(pl.Decimal(None, DECIMAL_PRECISION)))
                .otherwise(pl.col("wave"))
            )
            .sum()
            .alias("bonus_eligible_defi_wave"),
        ]
    )

    if historical:
        des_df = des_df.with_columns(
            pl.col("date").str.to_datetime().dt.replace_time_zone(None)
        )

    return des_df
