#ingetion/api_ingestion


 

import pandas as pd


 

import json


 

import urllib.request


 

import logging


 

from typing import Dict, Any



 




 

logger = logging.getLogger(__name__)



 




 

class APIIngestor:


 

    def __init__(self, endpoint_url: str, auth_token: str = None):


 

        self.endpoint_url = endpoint_url


 

        self.auth_token = auth_token



 




 

    def ingest(self, dataset_config: dict = None) -> pd.DataFrame:


 

        """


 

        Ingests data from a REST API endpoint.


 

        Returns a pandas DataFrame.


 

        """


 

        logger.info(f"Ingesting data from API endpoint: {self.endpoint_url}")


 

       


 

        req = urllib.request.Request(self.endpoint_url)


 

        if self.auth_token:


 

            req.add_header('Authorization', f'Bearer {self.auth_token}')


 

        req.add_header('Accept', 'application/json')


 

       


 

        try:


 

            with urllib.request.urlopen(req) as response:


 

                if response.status == 200:


 

                    data = json.loads(response.read().decode('utf-8'))


 

                   


 

                    # Assume data is a list of dicts, or contains a 'data' key with a list of dicts


 

                    if isinstance(data, dict) and 'data' in data:


 

                        records = data['data']


 

                    elif isinstance(data, list):


 

                        records = data


 

                    else:


 

                        raise ValueError("Unexpected API response format. Expected list of dicts or dict with 'data' key.")


 

                   


 

                    df = pd.DataFrame(records)


 

                    logger.info(f"Successfully ingested {len(df)} rows from API.")


 

                    return df


 

                else:


 

                    logger.error(f"API request failed with status: {response.status}")


 

                    raise Exception(f"API request failed with status: {response.status}")


 

        except Exception as e:


 

            logger.error(f"Failed to ingest from API: {str(e)}")


 

            raise e

