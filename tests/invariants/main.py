from tests.invariants.inv_maps import ONE_MANY_MAPS
from tests.invariants.inv_maps import ONE_ONE_MAPS
import polars as pl
from loguru import logger

from cache.proxy import get_account_endpoint_data
from s2_config import DECIMAL_PRECISION

hwhype_hist_df = get_account_endpoint_data("hwhype_999", historical=True)
hwhlp_hist_df = get_account_endpoint_data("hwhlp_999", historical=True)
hwusd_hist_df = get_account_endpoint_data("hwusd_999", historical=True)


hist_df = (
    pl.concat([hwhlp_hist_df, hwusd_hist_df, hwhype_hist_df])
    .select(
        "wallet_address",
        "protocol_id",
        "sub_protocol_id",
        "date",
        "points",
        "latest_usd_balance",
    )
    .with_columns(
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
    )
    .drop("points")
    .select(
        "wallet_address",
        "protocol_id",
        "sub_protocol_id",
        "date",
        "hwhype_invariant",
        "hwhlp_invariant",
        "hwusd_invariant",
    )
)

# logger.debug(hist_df)
# logger.debug(hist_df.select("protocol_id").unique().to_series().to_list())

for m in ONE_ONE_MAPS:
    # logger.debug
    src_processor = m.get("src_processor")
    ref_processor = m.get("ref_processor")
    src_addy = m.get("src_addy")
    point_col = m.get("point_col")
    ref_ignore_addys = m.get("ref_ignore_addys", [])

    if (
        src_processor is None
        or ref_processor is None
        or src_addy is None
        or point_col is None
    ):
        logger.error("Missing required fields in map")
        continue
    logger.debug(
        f"ref_processor: {ref_processor}, src_processor: {src_processor}, src_addy: {src_addy}, point_col: {point_col}"
    )

    src_df = (
        hist_df.filter(
            [
                pl.col("protocol_id") == src_processor,
                pl.col("wallet_address") == src_addy,
            ]
        )
        .select(point_col)
        .sum()
    )
    ref_df = (
        hist_df.filter(
            [
                pl.col("protocol_id") == ref_processor,
            ]
        )
        .filter(
            pl.when(len(ref_ignore_addys) > 0)
            .then(~pl.col("wallet_address").is_in(ref_ignore_addys))
            .otherwise(pl.lit(True)),
        )
        .select(point_col)
        .sum()
    )
    src_inv_points = src_df.select(point_col).item()
    ref_inv_points = ref_df.select(point_col).item()
    if ref_inv_points == 0:
        logger.error(f"{ref_processor} : Ref points is 0")
        continue
    percentage_diff = abs(round((1 - src_inv_points / ref_inv_points) * 100, 2))
    logger.info(f"ref_processor: {ref_processor}")
    # logger.info(f"src: {src_inv_points}")
    # logger.info(f"ref: {ref_inv_points}")
    if percentage_diff > 10:
        logger.error(
            f"{ref_processor} : check failed (diff: {percentage_diff}%) -> src: {src_inv_points}, ref: {ref_inv_points}"
        )
    elif percentage_diff > 5:
        logger.warning(
            f"{ref_processor} : check failed (diff: {percentage_diff}%) -> src: {src_inv_points}, ref: {ref_inv_points}"
        )
    else:
        logger.success(
            f"{ref_processor} : check passed (diff: {percentage_diff}%) -> src: {src_inv_points}, ref: {ref_inv_points}"
        )

for m in ONE_MANY_MAPS:
    src_processor = m.get("src_processor")
    ref_processors = m.get("ref_processors")
    src_addy = m.get("src_addy")
    point_col = m.get("point_col")
    ref_name = m.get("ref_name")

    if (
        src_processor is None
        or ref_processors is None
        or src_addy is None
        or point_col is None
    ):
        logger.error("Missing required fields in map")
        continue
    logger.debug(
        f"ref_processor: {ref_processors}, src_processor: {src_processor}, src_addy: {src_addy}, point_col: {point_col}"
    )


    src_df = (
        hist_df.filter(
            [
                pl.col("protocol_id") == src_processor,
                pl.col("wallet_address") == src_addy,
            ]
        )
        .select(point_col)
        .sum()
    )
    ref_df = (
        hist_df.filter(
            [
                pl.col("protocol_id").is_in(ref_processors),
            ]
        )
        .select(point_col)
        .sum()
    )
    src_inv_points = src_df.select(point_col).item()
    ref_inv_points = ref_df.select(point_col).item()
    if ref_inv_points == 0:
        logger.error(f"{ref_name} : Ref points is 0")
        continue
    percentage_diff = abs(round((1 - src_inv_points / ref_inv_points) * 100, 2))
    logger.info(f"ref_processor: {ref_name}")
    # logger.info(f"src: {src_inv_points}")
    # logger.info(f"ref: {ref_inv_points}")
    if percentage_diff > 10:
        logger.error(
            f"{ref_name} : check failed (diff: {percentage_diff}%) -> src: {src_inv_points}, ref: {ref_inv_points}"
        )
    elif percentage_diff > 5:
        logger.warning(
            f"{ref_name} : check failed (diff: {percentage_diff}%) -> src: {src_inv_points}, ref: {ref_inv_points}"
        )
    else:
        logger.success(
            f"{ref_name} : check passed (diff: {percentage_diff}%) -> src: {src_inv_points}, ref: {ref_inv_points}"
        )