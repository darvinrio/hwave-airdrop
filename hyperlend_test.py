from tests.invariants.main import test_invariant_matching
from tests.hyperlend.dist import test_dist_points_sum

DIST_DF_PATH = "./output/hyperlend/6_distribution.csv"
POINTS_DF_PATH = "./output/hyperlend/1_points.csv"


def test():
    test_invariant_matching()
    test_dist_points_sum(DIST_DF_PATH, POINTS_DF_PATH)


if __name__ == "__main__":
    test()
