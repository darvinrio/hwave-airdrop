import os
from dotenv import load_dotenv
from loguru import logger

from sources.api.sentio_endpoint import fetch_sentio_paginated_to_df

load_dotenv()
SENTIO_API_KEY = os.getenv("SENTIO_API_KEY")

logger.info("henlo there")

hwhype_endpoint = (
    "https://endpoint.sentio.xyz/swell-network/hwhype_999/account_latest_endpoint"
)
hwhype_df = fetch_sentio_paginated_to_df(
    hwhype_endpoint,
    SENTIO_API_KEY,
)
if hwhype_df.is_empty():
    logger.warning("hwhype sentio api return empty df, not updating data")
else:
    hwhype_df.write_csv("hwhype.csv")
