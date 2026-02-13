# refresh local data in cache

from cache.proxy import get_lazy_account_endpoint_data
from hyperlend_config import CACHE_DIR

assets = ["hwhype_999", "hwhlp_999", "hwusd_999"]
# TODO: add before and after checks in numbers and completeness
for asset in assets:
    get_lazy_account_endpoint_data(
        asset, historical=False, refresh=True, cache_dir=CACHE_DIR
    )
    get_lazy_account_endpoint_data(
        asset, historical=True, refresh=True, cache_dir=CACHE_DIR
    )
