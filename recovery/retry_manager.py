import time
import logging
from config.config_loader import config

logger = logging.getLogger(__name__)

class RetryManager:
    def __init__(self):
        self.max_retries = config['pipeline'].get('max_retries', 3)
        self.base_delay = config['pipeline'].get('retry_delay_seconds', 5)

    def execute_with_retry(self, func, *args, **kwargs):
        """
        Executes a function with exponential backoff retries. (US-029)
        """
        retries = 0
        while retries <= self.max_retries:
            try:
                return func(*args, **kwargs)
            except Exception as e:
                retries += 1
                if retries > self.max_retries:
                    logger.error(f"Max retries ({self.max_retries}) reached. Failing operation.")
                    raise e
                
                delay = self.base_delay * (2 ** (retries - 1)) # Exponential backoff
                logger.warning(f"Operation failed with error: {e}. Retrying in {delay} seconds (Attempt {retries}/{self.max_retries})...")
                time.sleep(delay)
