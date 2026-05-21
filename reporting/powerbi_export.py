#reporting

#reporting/ powerbi_export

import os

import pandas as pd

from datetime import datetime


 

class PowerBIExport:

    def __init__(self, output_dir="outputs"):

        # Always create paths relative to the project root (where main_pipeline.py is run)

        self.base_dir = os.path.abspath(output_dir)

        self.cleaned_dir = os.path.join(self.base_dir, "cleaned_data")

        self.error_dir = os.path.join(self.base_dir, "error_logs")

        self.metrics_dir = os.path.join(self.base_dir, "metrics")

        os.makedirs(self.cleaned_dir, exist_ok=True)

        os.makedirs(self.error_dir, exist_ok=True)

        os.makedirs(self.metrics_dir, exist_ok=True)


 

    def export_cleaned_data(self, df, pipeline_id="pipeline"):

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        path = os.path.join(self.cleaned_dir, f"{pipeline_id}_cleaned_{timestamp}.csv")

        df.to_csv(path, index=False)

        return os.path.abspath(path)

    def export_error_data(self, error_rows, pipeline_id="pipeline"):

         timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

         detail_path = os.path.join(self.error_dir, f"{pipeline_id}_errors_{timestamp}.csv")

         summary_path = os.path.join(self.error_dir, f"{pipeline_id}_error_summary_{timestamp}.csv")

         if not error_rows:

             error_rows = [{

             "error_type": "NO_ERRORS",

             "column": "N/A",

             "method": "N/A",

             "fill_value": "N/A",

             "count_replaced": 0

            }]

         detail_df = pd.DataFrame(error_rows)

         detail_df.to_csv(detail_path, index=False)

         if "count_replaced" not in detail_df.columns:

             detail_df["count_replaced"] = 1

         group_cols = [

             col for col in ["error_type", "column", "method", "fill_value"]


 

             if col in detail_df.columns

        ]

         summary_df = (

             detail_df.groupby(group_cols, dropna=False, as_index=False)["count_replaced"]

             .sum()

             .rename(columns={"count_replaced": "total_count"})

             )

         summary_df.to_csv(summary_path, index=False)

         return {

              "detail_path": os.path.abspath(detail_path),

              "summary_path": os.path.abspath(summary_path)

         }

    def export_metrics(self, metrics, pipeline_id="pipeline"):

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        path = os.path.join(self.metrics_dir, f"{pipeline_id}_metrics_{timestamp}.csv")

        pd.DataFrame([metrics]).to_csv(path, index=False)

        return os.path.abspath(path)


 