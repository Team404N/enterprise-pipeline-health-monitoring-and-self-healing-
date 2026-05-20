#validation/ quality_checks.py

import pandas as pd


 

import logging



 




 

logger = logging.getLogger(__name__)



 




 

class QualityChecker:


 

    def __init__(self, dataset_config: dict = None):


 

        """


 

        dataset_config: dict containing 'schema', 'primary_keys', etc.


 

        """


 

        self.dataset_config = dataset_config or {}


 

        self.primary_keys = self.dataset_config.get('primary_keys', [])


 

       


 

        # Extract required columns from schema


 

        schema = self.dataset_config.get('schema', {})


 

        self.required_columns = [col for col, rules in schema.items() if rules.get('required') is True]



 




 

    def handle_duplicates(self, df: pd.DataFrame):


 

        """


 

        Separates duplicate records into an error dataframe.


 

        """


 

        logger.info("Checking for duplicate records...")


 

       


 

        if df.empty:


 

            return df, pd.DataFrame()


 

           


 

        if self.primary_keys:


 

            existing_keys = [k for k in self.primary_keys if k in df.columns]


 

            if not existing_keys:


 

                return df, pd.DataFrame()


 

            duplicates_mask = df.duplicated(subset=existing_keys, keep='first')


 

        else:


 

            duplicates_mask = df.duplicated(keep='first')


 

           


 

        error_df = df[duplicates_mask].copy()


 

        if not error_df.empty:


 

            error_df['error_reason'] = "Duplicate Row"


 

           


 

        clean_df = df[~duplicates_mask].copy()


 

       


 

        if not error_df.empty:


 

            logger.warning(f"Found {len(error_df)} duplicate records.")


 

        else:


 

            logger.info("No duplicates found.")


 

           


 

        return clean_df, error_df



 




 

    def handle_missing_values(self, df: pd.DataFrame):


 

        """


 

        Separates records with missing required values into an error dataframe.


 

        """


 

        logger.info("Checking for missing values in required columns...")


 

       


 

        if df.empty:


 

            return df, pd.DataFrame()


 

           


 

        cols_to_check = self.required_columns if self.required_columns else df.columns


 

       


 

        error_rows = []


 

        clean_df = df.copy()


 

       


 

        for col in cols_to_check:


 

            if col in clean_df.columns:


 

                mask = clean_df[col].isna() | (clean_df[col] == '')


 

                if mask.any():


 

                    bad_rows = clean_df[mask].copy()


 

                    bad_rows['error_reason'] = f"Missing value in required column '{col}'"


 

                    error_rows.append(bad_rows)


 

                   


 

                    clean_df = clean_df[~mask]


 

                   


 

        error_df = pd.concat(error_rows, ignore_index=True) if error_rows else pd.DataFrame()


 

       


 

        if not error_df.empty:


 

            logger.info(f"Found {len(error_df)} rows with missing values.")


 

           


 

        return clean_df, error_df



 




 

    def run_all_checks(self, df: pd.DataFrame):


 

        clean_df, err_df1 = self.handle_duplicates(df)


 

        clean_df, err_df2 = self.handle_missing_values(clean_df)


 

       


 

        # Combine error dataframes


 

        frames = []


 

        if not err_df1.empty: frames.append(err_df1)


 

        if not err_df2.empty: frames.append(err_df2)


 

       


 

        error_df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


 

        return clean_df, error_df




 

