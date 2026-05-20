#config/config_load

import json

import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


 

def load_config(config_path=os.path.join(BASE_DIR, "config", "settings.json")):

    if not os.path.exists(config_path):

        raise FileNotFoundError(f"Configuration file not found at {config_path}")

    with open(config_path, "r") as f:

        return json.load(f)


 

config = load_config()

