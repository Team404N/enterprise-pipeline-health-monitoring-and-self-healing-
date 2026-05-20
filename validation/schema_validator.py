#validation/schema_validation.py

import pandas as pd


 

import logging


 

import sqlite3


 

import json


 

import hashlib


 

import os


 

from datetime import datetime



 




 

logger = logging.getLogger(__name__)



 




 

class SchemaValidator:


 

    def __init__(self, dataset_config: dict = None):


 

        """


 

        dataset_config: dict containing 'schema', 'column_mapping', 'json_schema', etc.


 

        """


 

        self.dataset_config = dataset_config or {}


 

        self.dataset_name = self.dataset_config.get('name', 'default_dataset')


 

        self.expected_schema = self.dataset_config.get('schema', {})


 

        self.column_mapping = self.dataset_config.get('column_mapping', {})


 

        self.json_schema = self.dataset_config.get('json_schema', {})


 

        self._log_schema_change()



 




 

    def _log_schema_change(self):


 

        """Logs schema changes to pipeline_metadata.db (TS-35)."""


 

        if not self.expected_schema:


 

            return


 

           


 

        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


 

        db_path = os.path.join(base_dir, "pipeline_metadata.db")


 

       


 

        schema_json_str = json.dumps(self.expected_schema, sort_keys=True)


 

        schema_hash = hashlib.sha256(schema_json_str.encode('utf-8')).hexdigest()


 

       


 

        try:


 

            with sqlite3.connect(db_path) as conn:


 

                cursor = conn.cursor()


 

                cursor.execute('''


 

                    CREATE TABLE IF NOT EXISTS schema_history (


 

                        id INTEGER PRIMARY KEY AUTOINCREMENT,


 

                        dataset_name TEXT,


 

                        schema_hash TEXT,


 

                        schema_json TEXT,


 

                        timestamp TEXT


 

                    )


 

                ''')


 

               


 

                # Check the most recent schema hash for this dataset


 

                cursor.execute('''


 

                    SELECT schema_hash FROM schema_history


 

                    WHERE dataset_name = ?


 

                    ORDER BY timestamp DESC LIMIT 1


 

                ''', (self.dataset_name,))


 

               


 

                row = cursor.fetchone()


 

               


 

                if row is None or row[0] != schema_hash:


 

                    # Schema has changed or is new, log it


 

                    cursor.execute('''


 

                        INSERT INTO schema_history (dataset_name, schema_hash, schema_json, timestamp)


 

                        VALUES (?, ?, ?, ?)


 

                    ''', (self.dataset_name, schema_hash, schema_json_str, datetime.utcnow().isoformat()))


 

                    conn.commit()


 

                    logger.info(f"Schema change logged for dataset '{self.dataset_name}' (hash: {schema_hash})")


 

        except Exception as e:


 

            logger.error(f"Failed to log schema change history: {e}")



 




 

    def validate_and_sanitize(self, df: pd.DataFrame):


 

        """


 

        Validates the DataFrame schema against the expected schema.


 

        Applies column mapping and default values.


 

        Returns:


 

            (clean_df, error_df): Tuple of DataFrames.


 

        """


 

        logger.info("Starting schema validation...")


 

        error_df = pd.DataFrame()



 




 

        # JSON Schema validation (US-006)


 

        if hasattr(self, 'json_schema') and self.json_schema:


 

            df, schema_errors = self.validate_json_schema(df)


 

            if not schema_errors.empty:


 

                error_df = pd.concat([error_df, schema_errors], ignore_index=True)


 

       


 

        if not self.expected_schema and not self.column_mapping:


 

            logger.info("No explicit schema or mapping defined, skipping strict schema validation.")


 

            return df, error_df


 

           


 

        clean_df = df.copy()


 

        error_rows = []


 

       


 

        # 1. Map columns (US-014)


 

        if self.column_mapping:


 

            clean_df.rename(columns=self.column_mapping, inplace=True)


 

            logger.info(f"Applied column mapping: {self.column_mapping}")


 

           


 

        # 2. Check for missing expected columns and insert default values (US-015, US-030)


 

        for col, rules in self.expected_schema.items():


 

            if col not in clean_df.columns:


 

                default_val = rules.get('default')


 

                if default_val is not None:


 

                    logger.info(f"Inserting missing column '{col}' with default value '{default_val}'.")


 

                    clean_df[col] = default_val


 

                else:


 

                    logger.warning(f"Missing expected column '{col}' and no default provided.")


 

                    clean_df[col] = pd.NA


 

       


 

        # 3. Type cast and validate (US-013)


 

        for col, rules in self.expected_schema.items():


 

            if col not in clean_df.columns:


 

                continue


 

               


 

            expected_type = rules.get('type')


 

            if not expected_type or clean_df[col].isna().all():


 

                continue # Skip type checking if column is completely empty/missing or no type defined


 

               


 

            try:


 

                if 'datetime' in expected_type:


 

                    converted = pd.to_datetime(clean_df[col], errors='coerce')


 

                elif expected_type == 'numeric':


 

                    converted = pd.to_numeric(clean_df[col], errors='coerce')


 

                else:


 

                    converted = clean_df[col].astype(expected_type)


 

               


 

                # Identify rows where conversion failed (became NaN when original was not NaN)


 

                if expected_type in ('numeric', 'datetime64', 'datetime'):


 

                    mask = clean_df[col].notna() & converted.isna()


 

                    if mask.any():


 

                        bad_rows = clean_df[mask].copy()


 

                        bad_rows['error_reason'] = f"Type cast failed for column '{col}' to '{expected_type}'"


 

                        error_rows.append(bad_rows)


 

                       


 

                        clean_df = clean_df[~mask]


 

                        converted = converted[~mask]


 

                       


 

                clean_df[col] = converted


 

            except Exception as e:


 

                logger.error(f"Type casting failed for column '{col}' to '{expected_type}': {e}")


 

                mask = clean_df[col].notna()


 

                if mask.any():


 

                    bad_rows = clean_df[mask].copy()


 

                    bad_rows['error_reason'] = f"Type cast failed for column '{col}' to '{expected_type}'"


 

                    error_rows.append(bad_rows)


 

                    clean_df = clean_df[~mask]


 

               


 

        if error_rows:


 

            error_df = pd.concat([error_df] + error_rows, ignore_index=True)


 

           


 

        logger.info(f"Schema validation completed. Clean rows: {len(clean_df)}, Error rows: {len(error_df)}")


 

        return clean_df, error_df



 




 

    def validate_json_schema(self, df: pd.DataFrame) -> tuple:


 

        """


 

        Validates the DataFrame against a defined JSON schema representation.


 

        Checks for required fields and basic structure.


 

        """


 

        logger.info("Running JSON Schema validation...")


 

        error_rows = []


 

        clean_df = df.copy()


 

       


 

        properties = self.json_schema.get('properties', {})


 

        required = self.json_schema.get('required', [])


 

       


 

        # Check required fields


 

        for req_field in required:


 

            if req_field not in clean_df.columns:


 

                bad_rows = clean_df.copy()


 

                bad_rows['error_reason'] = f"Missing required JSON schema field: {req_field}"


 

                error_rows.append(bad_rows)


 

                # If a required field is totally missing from the entire dataframe, we might want to return immediately


 

                # For this implementation, we will mark all rows as error


 

                clean_df = pd.DataFrame(columns=clean_df.columns)


 

                break


 

               


 

        # Additional checks can be added here (e.g. types based on JSON schema definition)


 

       


 

        if error_rows:


 

            error_df = pd.concat(error_rows, ignore_index=True)


 

        else:


 

            error_df = pd.DataFrame()


 

           


 

        return clean_df, error_df




 

