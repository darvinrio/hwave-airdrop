from tests.hyperlend.dist import test_dist_points_sum
from tests.hyperlend.sense_checks import main as sense_checks_main
from tests.invariants.main import test_invariant_matching

HIST_DIST_DF_PATH = "./output/hyperlend/6_distribution_historical.csv"
DIST_DF_PATH = "./output/hyperlend/7_distribution.csv"
POINTS_DF_PATH = "./output/hyperlend/1_points.csv"


def test():
    test_invariant_matching()
    test_dist_points_sum(HIST_DIST_DF_PATH, DIST_DF_PATH, POINTS_DF_PATH)
    sense_checks_main()


if __name__ == "__main__":
    test()
