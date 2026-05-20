

#file_ingestion.py


 

import pandas as pd


 

import os


 

import logging


 

from config.config_load import config as global_config



 




 

logger = logging.getLogger(__name__)



 




 

class FileIngestor:


 

    def __init__(self, data_dir="data"):


 

        self.data_dir = data_dir


 

        self.raw_dir = os.path.join(data_dir, "raw")


 

        os.makedirs(self.raw_dir, exist_ok=True)



 




 

    def ingest(self, file_name: str, dataset_config: dict = None) -> pd.DataFrame:


 

        """


 

        Ingests a single file from the data/raw directory.


 

        Automatically detects format based on extension.


 

        Applies ingestion parameters from dataset_config.


 

        """


 

        file_path = os.path.join(self.raw_dir, file_name)


 

       


 

        if not os.path.exists(file_path):


 

            logger.error(f"File not found: {file_path}")


 

            raise FileNotFoundError(f"File not found: {file_path}")



 




 

        _, ext = os.path.splitext(file_name)


 

        ext = ext.lower()



 




 

        logger.info(f"Ingesting file: {file_name} with format {ext}")


 

       


 

        # Ingestion params (US-009)


 

        ingest_params = {}


 

        if dataset_config and 'ingestion_params' in dataset_config:


 

            p = dataset_config['ingestion_params']


 

            ingest_params['delimiter'] = p.get('delimiter', ',')


 

            ingest_params['encoding'] = p.get('encoding', 'utf-8')


 

            header = p.get('header_row', 0)


 

            ingest_params['header'] = header if header is not None else 'infer'



 




 

        try:


 

            if ext == '.csv':


 

                df = pd.read_csv(file_path, **ingest_params)


 

            elif ext in ['.xls', '.xlsx']:


 

                # Drop delimiter/encoding for excel if needed, or pass only relevant ones


 

                df = pd.read_excel(file_path, header=ingest_params.get('header', 0))


 

            else:


 

                logger.error(f"Unsupported file format: {ext}")


 

                raise ValueError(f"Unsupported file format: {ext}. Supported: .csv, .xls, .xlsx")


 

           


 

            logger.info(f"Successfully ingested {len(df)} rows from {file_name}")


 

            return df


 

           


 

        except Exception as e:


 

            logger.error(f"Failed to ingest file {file_name}: {str(e)}")


 

            raise e



 




 

    def get_pending_files(self) -> list:


 

        """Returns a list of files in the raw directory pending ingestion."""


 

        if not os.path.exists(self.raw_dir):


 

            return []


 

       


 

        valid_exts = ['.csv', '.xls', '.xlsx']


 

        files = [f for f in os.listdir(self.raw_dir)


 

                 if os.path.isfile(os.path.join(self.raw_dir, f)) and


 

                 os.path.splitext(f)[1].lower() in valid_exts]


 

        return files






 

 


 