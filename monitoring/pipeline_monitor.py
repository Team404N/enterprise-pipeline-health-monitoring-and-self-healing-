 #mointroing/pipelin-mointory


 

import os


 

import csv


 

from datetime import datetime


 

import logging


 

from config.config_load import config


 

import time



 




 

logger = logging.getLogger(__name__)



 




 

class PipelineMonitor:


 

    def __init__(self):


 

        self.csv_log_file = config['monitoring'].get('csv_log_file', 'pipeline_runs.csv')


 

        self._init_csv()



 




 

    def _init_csv(self):


 

        if not os.path.exists(self.csv_log_file):


 

            with open(self.csv_log_file, mode='w', newline='', encoding='utf-8') as f:


 

                writer = csv.writer(f)


 

                writer.writerow(['run_id', 'file_name', 'status', 'start_time', 'end_time', 'duration_seconds', 'records_processed', 'error_message'])



 




 

    def start_run(self, file_name: str) -> str:


 

        """Logs the start of a pipeline run. Returns the run ID."""


 

        run_id = f"run_{int(time.time())}_{file_name}"


 

        self._append_row([run_id, file_name, 'RUNNING', datetime.utcnow().isoformat(), '', '', '', ''])


 

        logger.info(f"Started tracking run {run_id} for {file_name}")


 

        return run_id


 

       


 

    def _update_row(self, run_id: str, updates: dict):


 

        if not os.path.exists(self.csv_log_file):


 

            return


 

           


 

        rows = []


 

        with open(self.csv_log_file, mode='r', newline='', encoding='utf-8') as f:


 

            reader = csv.DictReader(f)


 

            fieldnames = reader.fieldnames


 

            for row in reader:


 

                if row['run_id'] == run_id:


 

                    row.update(updates)


 

                rows.append(row)


 

               


 

        with open(self.csv_log_file, mode='w', newline='', encoding='utf-8') as f:


 

            writer = csv.DictWriter(f, fieldnames=fieldnames)


 

            writer.writeheader()


 

            writer.writerows(rows)



 




 

    def _append_row(self, row_data: list):


 

        with open(self.csv_log_file, mode='a', newline='', encoding='utf-8') as f:


 

            writer = csv.writer(f)


 

            writer.writerow(row_data)



 




 

    def update_run_success(self, run_id: str, records_processed: int = 0):


 

        start_time = None


 

        with open(self.csv_log_file, mode='r', newline='', encoding='utf-8') as f:


 

            reader = csv.DictReader(f)


 

            for row in reader:


 

                if row['run_id'] == run_id:


 

                    start_time = datetime.fromisoformat(row['start_time'])


 

                    break


 

       


 

        end_time = datetime.utcnow()


 

        duration_seconds = (end_time - start_time).total_seconds() if start_time else 0.0


 

       


 

        updates = {


 

            'status': 'SUCCESS',


 

            'end_time': end_time.isoformat(),


 

            'duration_seconds': duration_seconds,


 

            'records_processed': records_processed


 

        }


 

        self._update_row(run_id, updates)


 

       


 

        self._check_sla(run_id, duration_seconds)


 

        logger.info(f"Run {run_id} marked as SUCCESS. Duration: {duration_seconds:.2f}s")



 




 

    def update_run_failed(self, run_id: str, error_msg: str):


 

        start_time = None


 

        with open(self.csv_log_file, mode='r', newline='', encoding='utf-8') as f:


 

            reader = csv.DictReader(f)


 

            for row in reader:


 

                if row['run_id'] == run_id:


 

                    start_time = datetime.fromisoformat(row['start_time'])


 

                    break


 

                   


 

        end_time = datetime.utcnow()


 

        duration_seconds = (end_time - start_time).total_seconds() if start_time else 0.0


 

       


 

        updates = {


 

            'status': 'FAILED',


 

            'end_time': end_time.isoformat(),


 

            'duration_seconds': duration_seconds,


 

            'error_message': error_msg


 

        }


 

        self._update_row(run_id, updates)


 

        logger.error(f"Run {run_id} marked as FAILED. Error: {error_msg}")



 




 

    def _check_sla(self, run_id: str, duration_seconds: float):


 

        sla_limit = config['pipeline'].get('sla_threshold_seconds', 300)


 

        if duration_seconds > sla_limit:


 

            logger.warning(f"SLA BREACH: Run {run_id} took {duration_seconds}s (limit {sla_limit}s)")



 







 

