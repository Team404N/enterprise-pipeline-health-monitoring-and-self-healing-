import argparse
import logging
import json
import os
import shutil
import pandas as pd
from datetime import datetime

from ingestion.file_ingestion import FileIngestor
from validation.schema_validator import SchemaValidator
from validation.quality_checks import QualityChecker
from monitoring.pipeline_monitor import PipelineMonitor
from recovery.retry_manager import RetryManager
from config.config_loader import config as global_config

# Set up logging
log_handlers = [logging.StreamHandler()]
if global_config['monitoring'].get('log_file'):
    log_handlers.append(logging.FileHandler(global_config['monitoring'].get('log_file')))

logging.basicConfig(
    level=getattr(logging, global_config['monitoring'].get('log_level', 'INFO')),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=log_handlers
)
logger = logging.getLogger("ETL_Pipeline")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def load_dataset_config():
    config_path = os.path.join(BASE_DIR, 'config', 'pipeline_config.json')
    if os.path.exists(config_path):
        with open(config_path, 'r') as f:
            return json.load(f).get('datasets', {}).get('default', {})
    return {}

def run_pipeline(dataset_config: dict = None):
    dataset_config = dataset_config or load_dataset_config()
    monitor = PipelineMonitor()
    retry_mgr = RetryManager()
    
    data_dir_setting = global_config['ingestion']['file_ingestion']['data_dir']
    abs_data_dir = os.path.join(BASE_DIR, data_dir_setting) if not os.path.isabs(data_dir_setting) else data_dir_setting
    ingestor = FileIngestor(data_dir=abs_data_dir)
    
    pending_files = ingestor.get_pending_files()
    if not pending_files:
        logger.info("No files found pending ingestion in data/raw/")
        return

    logger.info(f"Found {len(pending_files)} files to process.")

    for file_name in pending_files:
        logger.info(f"Starting pipeline for {file_name}")
        run_id = monitor.start_run(file_name)
        
        try:
            # 1. Extract
            df = retry_mgr.execute_with_retry(ingestor.ingest, file_name, dataset_config)
            
            # 2. Transform / Validate
            validator = SchemaValidator(dataset_config=dataset_config)
            clean_df, schema_errors = validator.validate_and_sanitize(df)
            
            quality = QualityChecker(dataset_config=dataset_config)
            clean_df, quality_errors = quality.run_all_checks(clean_df)
            
            # Combine all errors
            frames = []
            if not schema_errors.empty: frames.append(schema_errors)
            if not quality_errors.empty: frames.append(quality_errors)
            all_errors_df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
            
            # 3. Load
            target_dir = os.path.join(BASE_DIR, "data", "target")
            os.makedirs(target_dir, exist_ok=True)
            target_path = os.path.join(target_dir, f"clean_{file_name}")
            clean_df.to_csv(target_path, index=False)
            logger.info(f"Clean dataset saved to {target_path}")
            
            # Save errors data
            errors_dir = os.path.join(BASE_DIR, "data", "errors")
            os.makedirs(errors_dir, exist_ok=True)
            if not all_errors_df.empty:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                error_file = f"errors_{timestamp}_{file_name}"
                error_path = os.path.join(errors_dir, error_file)
                
                # Reorder columns to put error_reason first
                cols = all_errors_df.columns.tolist()
                if 'error_reason' in cols:
                    cols.insert(0, cols.pop(cols.index('error_reason')))
                    all_errors_df = all_errors_df[cols]
                    
                all_errors_df.to_csv(error_path, index=False)
                logger.warning(f"Error dataset saved to {error_path} ({len(all_errors_df)} records)")
            
            # Archive the raw file so we don't process it again (US-008 conceptual)
            archive_dir = os.path.join(BASE_DIR, "data", "archive")
            os.makedirs(archive_dir, exist_ok=True)
            shutil.move(os.path.join(ingestor.raw_dir, file_name), os.path.join(archive_dir, file_name))
            
            logger.info(f"Pipeline completed successfully for {file_name}. Clean rows: {len(clean_df)}, Error rows: {len(all_errors_df)}")
            monitor.update_run_success(run_id, records_processed=len(clean_df))
            
        except Exception as e:
            logger.error(f"Pipeline failed for {file_name}: {e}")
            monitor.update_run_failed(run_id, str(e))
            
            errors_dir = os.path.join(BASE_DIR, "data", "errors")
            os.makedirs(errors_dir, exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            error_df = pd.DataFrame({"failed_file": [file_name], "error_reason": [str(e)]})
            error_path = os.path.join(errors_dir, f"fatal_error_{timestamp}_{file_name}")
            error_df.to_csv(error_path, index=False)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the generic ETL pipeline on all files in data/raw/")
    args = parser.parse_args()
    
    run_pipeline()
