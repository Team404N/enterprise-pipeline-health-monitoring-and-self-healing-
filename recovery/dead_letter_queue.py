#recovery

#dead_letter_queue

import os


 

import pandas as pd


 

import logging


 

from datetime import datetime



 




 

logger = logging.getLogger(__name__)



 




 

class DeadLetterQueue:


 

    def __init__(self, dlq_dir="data/dlq"):


 

        self.dlq_dir = dlq_dir


 

        os.makedirs(self.dlq_dir, exist_ok=True)



 




 

    def route_failed_records(self, df: pd.DataFrame, file_source: str, reason: str):


 

        """


 

        Routes failed records to the DLQ (US-031, US-032).


 

        """


 

        if df.empty:


 

            return


 

           


 

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")


 

        dlq_filename = f"dlq_{timestamp}_{file_source}.csv"


 

        dlq_path = os.path.join(self.dlq_dir, dlq_filename)


 

       


 

        # Add metadata


 

        df['dlq_reason'] = reason


 

        df['dlq_timestamp'] = timestamp


 

       


 

        df.to_csv(dlq_path, index=False)


 

        logger.warning(f"Routed {len(df)} records to DLQ: {dlq_path} (Reason: {reason})")

