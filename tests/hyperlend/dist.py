import polars as pl
from loguru import logger


def test_dist_points_sum(hist_dist_df_path, dist_df_path, points_df_path):
    # check if points sum to points_df sum
    hist_dist_df = pl.scan_csv(hist_dist_df_path)
    dist_df = pl.scan_csv(dist_df_path)
    points_df = pl.scan_csv(points_df_path)

    dist_points_sum = dist_df.select("points").sum().collect().item()
    hist_dist_points_sum = hist_dist_df.select("points").sum().collect().item()
    points_sum = points_df.select("totalPoints").sum().collect().item()
    points_total_sum = points_df.select("totalPoints").head(1).collect().item()
    threshold = 0.1
    diff1 = abs(dist_points_sum - points_sum)
    diff2 = abs(dist_points_sum - points_total_sum)
    diff3 = abs(hist_dist_points_sum - points_sum)
    if diff1 > threshold:
        logger.error(
            f"Points sum mismatch: Dist:{dist_points_sum} != Points:{points_sum} (Diff: {diff1}) (Threshold: {threshold})"
        )
    else:
        logger.info(
            f"Points sum matched: Dist:{dist_points_sum} == Points:{points_sum} (Diff: {diff1}) (Threshold: {threshold})"
        )
    if diff2 > threshold:
        logger.error(
            f"Points sum mismatch: Dist:{dist_points_sum} != Total:{points_total_sum} (Diff: {diff2}) (Threshold: {threshold})"
        )
    else:
        logger.info(
            f"Points sum matched: Dist:{dist_points_sum} == Total:{points_total_sum} (Diff: {diff2}) (Threshold: {threshold})"
        )
    if diff3 > threshold:
        logger.error(
            f"Points sum mismatch: HistDist:{hist_dist_points_sum} != Points:{points_sum} (Diff: {diff3}) (Threshold: {threshold})"
        )
    else:
        logger.info(
            f"Points sum matched: HistDist:{hist_dist_points_sum} == Points:{points_sum} (Diff: {diff3}) (Threshold: {threshold})"
        )
