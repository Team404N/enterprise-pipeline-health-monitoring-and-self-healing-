#validation/ missing_value_handler.py

import pandas as pd

import numpy as np

class MissingValueHandler:

    def __init__(self, strategy="auto", treat_zero_as_missing=True):

        self.strategy = strategy

        self.treat_zero_as_missing = treat_zero_as_missing

    def fill_missing_values(self, df):

        df = df.copy()

        fill_log = []

        for column in df.columns:

            series = df[column]

            # ----------------------------

            # NUMERIC COLUMNS

            # ----------------------------

            if pd.api.types.is_numeric_dtype(series):

                numeric = pd.to_numeric(series, errors="coerce").astype(float)

                if self.treat_zero_as_missing:

                    mask = numeric.isna() | (numeric == 0)

                    valid = numeric[(~numeric.isna()) & (numeric != 0)]

                else:

                    mask = numeric.isna()

                    valid = numeric.dropna()

                count_replaced = int(mask.sum())

                if count_replaced == 0:

                    continue

                if valid.empty:

                    fill_value = 1

                    method = "default"

                else:

                    if self.strategy == "median":

                        fill_value = float(valid.median())

                        method = "median"

                    elif self.strategy == "mode":

                        fill_value = float(valid.mode().iloc[0])

                        method = "mode"

                    else:

                        fill_value = float(valid.mean())

                        method = "mean"

                # Preserve integer columns

                if pd.api.types.is_integer_dtype(series):

                    fill_value = int(round(fill_value))

                df[column] = pd.to_numeric(df[column], errors="coerce")

                df.loc[mask, column] = fill_value

            # ----------------------------

            # TEXT COLUMNS

            # ----------------------------

            else:

                text = series.astype("string")

                mask = text.isna() | (text.str.strip() == "")

                count_replaced = int(mask.sum())

                if count_replaced == 0:

                    continue

                valid = text[~mask]

                if valid.empty:

                    fill_value = "UNKNOWN"

                    method = "default"

                else:

                    fill_value = str(valid.mode().iloc[0])

                    method = "mode"

                df.loc[mask, column] = fill_value

            fill_log.append({

                "column": column,

                "method": method,

                "fill_value": fill_value,

                "count_replaced": count_replaced

            })

        return df, fill_log