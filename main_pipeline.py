#main_pipeline.py
import json

import os

import time

from datetime import datetime

import pandas as pd

from monitoring.checkpoint_manager import CheckpointManager

from validation.missing_value_handler import MissingValueHandler

from reporting.powerbi_export import PowerBIExport

from config.dataset_router import detect_dataset_type

PIPELINE_ID = "enterprise_health_pipeline"

CONFIG_PATH = os.path.join("config", "pipeline_config.json")

def load_dataset_config(file_path, config_path=CONFIG_PATH):

    with open(config_path, "r", encoding="utf-8") as f:

        config = json.load(f)

    file_name = os.path.basename(file_path)

    datasets = config.get("datasets", {})

    if file_name in datasets:

        return datasets[file_name]

    if "default" in datasets:

        return datasets["default"]

    raise ValueError(f"No configuration found for {file_name}")


 

def stage_ingestion(file_path, dataset_config):

    dataset_type = detect_dataset_type(file_path)

    params = dataset_config.get("ingestion_params", {})

    delimiter = params.get("delimiter", ",")

    encoding = params.get("encoding", "utf-8")

    header_row = params.get("header_row", 0)

    if dataset_type == "csv":

        return pd.read_csv(file_path, delimiter=delimiter, encoding=encoding, header=header_row)

    if dataset_type == "excel":

        return pd.read_excel(file_path, header=header_row)

    if dataset_type == "json":

        return pd.read_json(file_path)

    raise ValueError(f"Unsupported dataset type: {dataset_type}")


 

def align_to_schema(df, dataset_config):

    schema = dataset_config.get("schema", {})

    for column, rules in schema.items():

        if column not in df.columns:

            df[column] = rules.get("default", None)

    ordered = list(schema.keys())

    extras = [c for c in df.columns if c not in ordered]

    return df[ordered + extras]

def stage_validation(df, dataset_config):

    """

    Validates and self-heals the dataset.

    Returns:

        df          -> cleaned DataFrame

        error_rows  -> list of validation and self-healing logs

    """

    error_rows = []

    # --------------------------------------------------

    # 1. Detect and remove full duplicate rows

    # --------------------------------------------------

    duplicate_mask = df.duplicated()

    duplicate_count = int(duplicate_mask.sum())

    if duplicate_count > 0:

        error_rows.append({

            "error_type": "DUPLICATE_ROWS_REMOVED",

            "column": "ALL_COLUMNS",

            "method": "drop_duplicates",

            "fill_value": "",

            "count_replaced": duplicate_count

        })

        df = df.drop_duplicates()

    # --------------------------------------------------

    # 2. Detect and remove primary key duplicates

    # --------------------------------------------------

    primary_keys = dataset_config.get("primary_keys", [])

    if primary_keys:

        pk_mask = df.duplicated(subset=primary_keys, keep=False)

        pk_count = int(pk_mask.sum())

        if pk_count > 0:

            error_rows.append({

                "error_type": "PRIMARY_KEY_DUPLICATES_REMOVED",

                "column": ",".join(primary_keys),

                "method": "drop_duplicates_keep_first",

                "fill_value": "",

                "count_replaced": pk_count

            })

            df = df.drop_duplicates(

                subset=primary_keys,

                keep="first"

            )

    # -------------------------------------------------

    # 3. Fill missing and zero values

    # --------------------------------------------------

    from validation.missing_value_handler import MissingValueHandler

    handler = MissingValueHandler(

        strategy="auto",

        treat_zero_as_missing=True

    )

    # IMPORTANT: This function must return (df, fill_log)

    df, fill_log = handler.fill_missing_values(df)

    # -------------------------------------------------

    # 4. Convert fill log into error rows

    # --------------------------------------------------

    for item in fill_log:

        error_rows.append({

            "error_type": "MISSING_OR_ZERO_VALUE_FILLED",

            "column": item["column"],

            "method": item["method"],

            "fill_value": item["fill_value"],

            "count_replaced": item["count_replaced"]

        })

    # --------------------------------------------------

    # 5. Ensure there is at least one row in the error log

    # --------------------------------------------------

    if not error_rows:

        error_rows.append({

            "error_type": "NO_ERRORS",

            "column": "",

            "method": "",

            "fill_value": "",

            "count_replaced": 0

        })

    # --------------------------------------------------

    # 6. CRITICAL: Return both values

    # --------------------------------------------------

    return df, error_rows


 

    # Fill missing values

    handler = MissingValueHandler(strategy="auto", treat_zero_as_missing=True)

    df, fill_log = handler.fill_missing_values(df)

    for item in fill_log:

      error_rows.append({

        "error_type": "MISSING_OR_ZERO_VALUE_FILLED",

        "column": item["column"],

        "method": item["method"],

        "fill_value": item["fill_value"],

        "count_replaced": item["count_replaced"]

    })


 

def stage_load(df):

    final_dir = os.path.abspath(os.path.join("outputs", "final"))

    os.makedirs(final_dir, exist_ok=True)

    final_path = os.path.join(

        final_dir,

        f"{PIPELINE_ID}_final_cleaned_dataset.csv"

    )

    df.to_csv(final_path, index=False)

    return os.path.abspath(final_path)


 

def calculate_metrics(df, error_rows, start_time, dataset_name):

    runtime_seconds = round(time.time() - start_time, 2)


 

    return {

        "pipeline_id": PIPELINE_ID,

        "dataset_name": dataset_name,

        "status": "SUCCESS",

        "total_records": len(df),

        "error_records": len(error_rows),

        "health_score": 100.0,

        "runtime_seconds": runtime_seconds,

        "execution_timestamp": datetime.now().isoformat()

    }


 

def run_pipeline(file_path):

    if not os.path.exists(file_path):

        raise FileNotFoundError(f"Input file not found: {file_path}")

    # Create a unique pipeline ID for this dataset

    dataset_name = os.path.basename(file_path)

    dataset_base = os.path.splitext(dataset_name)[0]

    pipeline_id = f"enterprise_health_pipeline_{dataset_base}"

    # Load dataset-specific configuration

    dataset_config = load_dataset_config(file_path)

    checkpoint = CheckpointManager()

    exporter = PowerBIExport()

    print("=" * 70)

    print("ENTERPRISE HEALTH MONITORING AND SELF-HEALING PIPELINE")

    print("=" * 70)

    print(f"Dataset Name : {dataset_name}")

    print(f"Pipeline ID  : {pipeline_id}")

    print(f"Primary Keys : {dataset_config.get('primary_keys', [])}")

    start_time = time.time()

    stage_name = "INGESTION"

    try:

        # ------------------------------------------------------

        # 1. INGESTION

        # ------------------------------------------------------

        print("\nRunning Stage: INGESTION")

        df = stage_ingestion(file_path, dataset_config)

        df = align_to_schema(df, dataset_config)

        print(f"Records Ingested: {len(df)}")

        # ------------------------------------------------------

        # 2. VALIDATION + SELF-HEALING

        # ------------------------------------------------------

        stage_name = "VALIDATION"

        print("\nRunning Stage: VALIDATION")

        df, error_rows = stage_validation(df, dataset_config)

        # Export detailed and summary error logs

        error_paths = exporter.export_error_data(error_rows, pipeline_id)

        print(f"Validation Issues Logged: {len(error_rows)}")

        if isinstance(error_paths, dict):

            print(f"Error Detail File : {error_paths['detail_path']}")

            print(f"Error Summary File: {error_paths['summary_path']}")

        # ------------------------------------------------------

        # 3. LOAD

        # ------------------------------------------------------

        stage_name = "LOAD"

        print("\nRunning Stage: LOAD")

        # Save final cleaned dataset with dataset-specific name

        final_dir = os.path.abspath(os.path.join("outputs", "final"))

        os.makedirs(final_dir, exist_ok=True)

        final_path = os.path.join(

            final_dir,

            f"{pipeline_id}_final_cleaned_dataset.csv"

        )

        df.to_csv(final_path, index=False)

        # Export cleaned data for Power BI

        cleaned_path = exporter.export_cleaned_data(df, pipeline_id)

        print(f"Final Cleaned Dataset: {final_path}")

        print(f"Power BI Cleaned Export: {cleaned_path}")

        # ------------------------------------------------------

        # 4. METRICS

        # ------------------------------------------------------

        metrics = calculate_metrics(

            df=df,

            error_rows=error_rows,

            start_time=start_time,

            dataset_name=dataset_name

        )

        metrics["pipeline_id"] = pipeline_id

        metrics_path = exporter.export_metrics(metrics, pipeline_id)

        # Clear checkpoint after success

        checkpoint.clear()

        print("\nPipeline completed successfully.")

        print(f"Metrics Export: {metrics_path}")

        print(f"Health Score: {metrics['health_score']}%")

    except Exception as e:

        checkpoint.save(

            pipeline_id=pipeline_id,

            stage=stage_name,

            status="FAILED",

            error_message=str(e)

        )

        print(f"\nPipeline failed at stage {stage_name}: {e}")

        raise

if __name__ == "__main__":

    raw_folder = os.path.join("data", "raw")

    supported_extensions = (".csv", ".xlsx", ".xls", ".json")

    if not os.path.exists(raw_folder):

        raise FileNotFoundError(

            f"Raw data folder not found: {os.path.abspath(raw_folder)}"

        )

    # Collect all datasets

    input_files = []

    for file_name in os.listdir(raw_folder):

        if file_name.lower().endswith(supported_extensions):

            input_files.append(os.path.join(raw_folder, file_name))

    if not input_files:

        raise FileNotFoundError(

            f"No supported datasets found in: {os.path.abspath(raw_folder)}"

        )

    print("=" * 80)

    print("AUTOMATIC DATASET DETECTION")

    print("=" * 80)

    print(f"Raw Folder: {os.path.abspath(raw_folder)}")

    print(f"Total Datasets Found: {len(input_files)}")

    # Process every dataset in the raw folder

    for index, input_file in enumerate(sorted(input_files), start=1):

        print("\n" + "#" * 80)

        print(f"PROCESSING DATASET {index} OF {len(input_files)}")

        print(f"Input File Path: {os.path.abspath(input_file)}")

        print("#" * 80)

        try:

            run_pipeline(input_file)

            print(f"SUCCESS: {os.path.basename(input_file)} processed successfully.")

        except Exception as e:

            print(f"FAILED: {os.path.basename(input_file)}")

            print(f"Reason: {e}")

            print("Continuing with the next dataset...")

    print("\n" + "=" * 80)

    print("ALL DATASETS HAVE BEEN PROCESSED")

    print("=" * 80)