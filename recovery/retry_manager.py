#recovery/retry_manager.py

import time


 

import logging


 

import sqlite3


 

import os


 

from datetime import datetime, timezone


 

from config.config_load import config



 




 

logger = logging.getLogger(__name__)



 




 

class RetryManager:


 

    def __init__(self, component_name='default'):


 

        self.max_retries = config['pipeline'].get('max_retries', 3)


 

        self.base_delay = config['pipeline'].get('retry_delay_seconds', 5)


 

        self.component_name = component_name


 

        self.cb_threshold = 5 # Circuit breaker failure threshold


 

        self.cb_timeout = 60 # Timeout in seconds before half-open


 

       


 

        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


 

        self.db_path = os.path.join(base_dir, "pipeline_metadata.db")


 

        self._init_db()



 




 

    def _init_db(self):


 

        try:


 

            with sqlite3.connect(self.db_path) as conn:


 

                cursor = conn.cursor()


 

                cursor.execute('''


 

                    CREATE TABLE IF NOT EXISTS circuit_breaker_state (


 

                        component_name TEXT PRIMARY KEY,


 

                        status TEXT,


 

                        failure_count INTEGER,


 

                        last_failure_time REAL


 

                    )


 

                ''')


 

                cursor.execute('''


 

                    INSERT OR IGNORE INTO circuit_breaker_state (component_name, status, failure_count, last_failure_time)


 

                    VALUES (?, 'CLOSED', 0, 0)


 

                ''', (self.component_name,))


 

                conn.commit()


 

        except Exception as e:


 

            logger.error(f"Failed to init circuit breaker DB: {e}")



 




 

    def _get_state(self):


 

        try:


 

            with sqlite3.connect(self.db_path) as conn:


 

                cursor = conn.cursor()


 

                cursor.execute('SELECT status, failure_count, last_failure_time FROM circuit_breaker_state WHERE component_name = ?', (self.component_name,))


 

                return cursor.fetchone()


 

        except Exception:


 

            return ('CLOSED', 0, 0)



 




 

    def _update_state(self, status, failure_count, last_failure_time):


 

        try:


 

            with sqlite3.connect(self.db_path) as conn:


 

                cursor = conn.cursor()


 

                cursor.execute('''


 

                    UPDATE circuit_breaker_state


 

                    SET status = ?, failure_count = ?, last_failure_time = ?


 

                    WHERE component_name = ?


 

                ''', (status, failure_count, last_failure_time, self.component_name))


 

                conn.commit()


 

        except Exception as e:


 

            logger.error(f"Failed to update circuit breaker state: {e}")



 




 

    def execute_with_retry(self, func, *args, **kwargs):


 

        """


 

        Executes a function with exponential backoff retries and Circuit Breaker (TS-29, TS-36).


 

        """


 

        # Circuit Breaker Check


 

        status, fail_count, last_fail = self._get_state()


 

        now = time.time()


 

       


 

        if status == 'OPEN':


 

            if (now - last_fail) > self.cb_timeout:


 

                logger.info(f"Circuit Breaker for {self.component_name} transitioning to HALF_OPEN")


 

                self._update_state('HALF_OPEN', fail_count, last_fail)


 

            else:


 

                raise Exception(f"Circuit Breaker OPEN for {self.component_name}. Execution blocked.")


 

               


 

        retries = 0


 

        while retries <= self.max_retries:


 

            try:


 

                result = func(*args, **kwargs)


 

               


 

                # If we succeed and it was HALF_OPEN or had failures, reset to CLOSED


 

                if status != 'CLOSED' or fail_count > 0:


 

                    self._update_state('CLOSED', 0, 0)


 

                    logger.info(f"Circuit Breaker for {self.component_name} reset to CLOSED")


 

                   


 

                return result


 

               


 

            except Exception as e:


 

                retries += 1


 

                if retries > self.max_retries:


 

                    logger.error(f"Max retries ({self.max_retries}) reached. Failing operation.")


 

                   


 

                    # Update Circuit Breaker State on Failure


 

                    status, fail_count, last_fail = self._get_state()


 

                    new_fail_count = fail_count + 1


 

                   


 

                    if status == 'HALF_OPEN' or new_fail_count >= self.cb_threshold:


 

                        logger.error(f"Circuit Breaker for {self.component_name} tripped to OPEN")


 

                        self._update_state('OPEN', new_fail_count, now)


 

                    else:


 

                        self._update_state(status, new_fail_count, now)


 

                       


 

                    raise e


 

               


 

                delay = self.base_delay * (2 ** (retries - 1)) # Exponential backoff


 

                logger.warning(f"Operation failed with error: {e}. Retrying in {delay} seconds (Attempt {retries}/{self.max_retries})...")


 

                time.sleep(delay)



 

 

 

