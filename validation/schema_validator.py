import pandas as pd
import logging

logger = logging.getLogger(__name__)

class SchemaValidator:
    def __init__(self, dataset_config: dict = None):
        """
        dataset_config: dict containing 'schema', 'column_mapping', etc.
        """
        self.dataset_config = dataset_config or {}
        self.expected_schema = self.dataset_config.get('schema', {})
        self.column_mapping = self.dataset_config.get('column_mapping', {})

    def validate_and_sanitize(self, df: pd.DataFrame):
        """
        Validates the DataFrame schema against the expected schema.
        Applies column mapping and default values.
        Returns:
            (clean_df, error_df): Tuple of DataFrames.
        """
        logger.info("Starting schema validation...")
        error_df = pd.DataFrame()
        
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
            error_df = pd.concat(error_rows, ignore_index=True)
            
        logger.info(f"Schema validation completed. Clean rows: {len(clean_df)}, Error rows: {len(error_df)}")
        return clean_df, error_df

