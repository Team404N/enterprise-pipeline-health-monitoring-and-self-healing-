#dataset_router/config

import os

SUPPORTED_EXTENSIONS = {

    ".csv": "csv",

    ".xlsx": "excel",

    ".xls": "excel",

    ".json": "json"

}


 

def detect_dataset_type(file_path):

    _, ext = os.path.splitext(file_path.lower())

    if ext not in SUPPORTED_EXTENSIONS:

        raise ValueError(f"Unsupported file format: {ext}")

    return SUPPORTED_EXTENSIONS[ext]





 

