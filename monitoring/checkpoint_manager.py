#monitoring

#monitoring/checkpoints_manager.py


 

import json


 

import os


 

from datetime import datetime



 




 

CHECKPOINT_FILE = os.path.join("data", "checkpoint.json")




 




 

class CheckpointManager:


 

    def __init__(self, checkpoint_file=CHECKPOINT_FILE):


 

        self.checkpoint_file = checkpoint_file


 

        os.makedirs(os.path.dirname(self.checkpoint_file), exist_ok=True)



 




 

    def save(self, pipeline_id, stage, status="FAILED", error_message=""):


 

        data = {


 

            "pipeline_id": pipeline_id,


 

            "last_failed_stage": stage,


 

            "status": status,


 

            "error_message": error_message,


 

            "timestamp": datetime.now().isoformat()


 

        }


 

        with open(self.checkpoint_file, "w", encoding="utf-8") as f:


 

            json.dump(data, f, indent=4)



 




 

    def load(self):


 

        if not os.path.exists(self.checkpoint_file):


 

            return None


 

        with open(self.checkpoint_file, "r", encoding="utf-8") as f:


 

            return json.load(f)



 




 

    def clear(self):


 

        if os.path.exists(self.checkpoint_file):


 

            os.remove(self.checkpoint_file)



