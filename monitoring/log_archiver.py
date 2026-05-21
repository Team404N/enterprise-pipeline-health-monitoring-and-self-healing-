#monitoring /log_archiver


 

import os


 

import zipfile


 

from datetime import datetime, timedelta


 

import logging


 

from config.config_load import config



 




 

logging.basicConfig(level=logging.INFO)


 

logger = logging.getLogger("LogArchiver")



 




 

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


 

LOG_FILE = os.path.join(BASE_DIR, config.get("monitoring", {}).get("log_file", "pipeline.log"))



 




 

def archive_logs(retention_days=7):


 

    """


 

    Archives log files older than `retention_days` and clears the main log file


 

    if it gets too big, moving old contents to an archive.


 

    """


 

    if not os.path.exists(LOG_FILE):


 

        logger.info(f"Log file {LOG_FILE} does not exist. Nothing to archive.")


 

        return



 




 

    archive_dir = os.path.join(BASE_DIR, "monitoring", "log_archives")


 

    os.makedirs(archive_dir, exist_ok=True)


 

   


 

    file_stat = os.stat(LOG_FILE)


 

    last_modified = datetime.fromtimestamp(file_stat.st_mtime)


 

   


 

    # Simple log rotation: if log file is larger than 10MB or older than retention, archive it


 

    if file_stat.st_size > 10 * 1024 * 1024 or (datetime.now() - last_modified) > timedelta(days=retention_days):


 

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")


 

        archive_name = os.path.join(archive_dir, f"pipeline_log_{timestamp}.zip")


 

       


 

        try:


 

            with zipfile.ZipFile(archive_name, 'w', zipfile.ZIP_DEFLATED) as zipf:


 

                zipf.write(LOG_FILE, os.path.basename(LOG_FILE))


 

           


 

            # Clear the original log file


 

            open(LOG_FILE, 'w').close()


 

            logger.info(f"Successfully archived log to {archive_name}")


 

        except Exception as e:


 

            logger.error(f"Failed to archive log: {e}")



 




 

if __name__ == "__main__":


 

    archive_logs()



 