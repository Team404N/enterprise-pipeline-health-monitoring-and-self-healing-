#db_ingestion


 

import pandas as pd


 

import sqlite3


 

import logging


 

import os



 




 

logger = logging.getLogger(__name__)



 




 

class DBIngestor:


 

    def __init__(self, db_path: str = "data/source_db.sqlite"):


 

        self.db_path = db_path



 




 

    def ingest(self, query: str, dataset_config: dict = None) -> pd.DataFrame:


 

        """


 

        Ingests data from a SQLite database using a query.


 

        Returns a pandas DataFrame.


 

        """


 

        logger.info(f"Ingesting data from DB: {self.db_path} with query: {query}")


 

       


 

        if not os.path.exists(self.db_path):


 

            logger.error(f"Database file not found: {self.db_path}")


 

            raise FileNotFoundError(f"Database file not found: {self.db_path}")



 




 

        try:


 

            with sqlite3.connect(self.db_path) as conn:


 

                df = pd.read_sql_query(query, conn)


 

                logger.info(f"Successfully ingested {len(df)} rows from DB.")


 

                return df


 

        except Exception as e:


 

            logger.error(f"Failed to ingest from DB: {str(e)}")


 

            raise e


 