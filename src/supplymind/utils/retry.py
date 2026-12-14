import time
import logging

from groq import RateLimitError

logger = logging.getLogger(__name__)


def retry_on_rate_limit(
    function,
    max_retries=3,
):

    for attempt in range(max_retries):

        try:
            return function()

        except RateLimitError:

            if attempt == max_retries - 1:
                raise

            wait_time = 8 * (2 ** attempt)

            logger.warning(
                "Groq rate limit reached. "
                "Retrying in %s seconds.",
                wait_time,
            )

            time.sleep(wait_time)