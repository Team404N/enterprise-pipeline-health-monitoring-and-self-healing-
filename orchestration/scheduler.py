#orchestration

#scheduler


 

import time


 

import logging


 

from datetime import datetime


 

import subprocess


 

import os



 




 

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')


 

logger = logging.getLogger("PipelineScheduler")



 




 

class SimpleCronScheduler:


 

    def __init__(self, cron_expr: str, command: str, cwd: str):


 

        self.cron_expr = cron_expr


 

        self.command = command


 

        self.cwd = cwd



 




 

    def _match_cron(self, cron_part: str, time_part: int) -> bool:


 

        if cron_part == '*':


 

            return True


 

        if cron_part.startswith('*/'):


 

            try:


 

                divisor = int(cron_part[2:])


 

                return time_part % divisor == 0


 

            except ValueError:


 

                return False


 

        try:


 

            return int(cron_part) == time_part


 

        except ValueError:


 

            return False



 




 

    def is_time_to_run(self, dt: datetime) -> bool:


 

        parts = self.cron_expr.split()


 

        if len(parts) != 5:


 

            logger.error(f"Invalid cron expression: {self.cron_expr}")


 

            return False


 

           


 

        minute, hour, day, month, dow = parts


 

       


 

        return (self._match_cron(minute, dt.minute) and


 

                self._match_cron(hour, dt.hour) and


 

                self._match_cron(day, dt.day) and


 

                self._match_cron(month, dt.month) and


 

                self._match_cron(dow, dt.weekday()))



 




 

    def start(self):


 

        logger.info(f"Starting scheduler for '{self.command}' with cron '{self.cron_expr}'")


 

       


 

        # We need to ensure we don't run multiple times in the same minute


 

        last_run_minute = None


 

       


 

        try:


 

            while True:


 

                now = datetime.now()


 

                current_minute = (now.year, now.month, now.day, now.hour, now.minute)


 

               


 

                if current_minute != last_run_minute and self.is_time_to_run(now):


 

                    logger.info(f"Cron matched ({self.cron_expr}). Executing pipeline...")


 

                    try:


 

                        subprocess.run(self.command, cwd=self.cwd, shell=True)


 

                    except Exception as e:


 

                        logger.error(f"Failed to execute pipeline: {e}")


 

                    last_run_minute = current_minute


 

                   


 

                time.sleep(10) # check every 10 seconds


 

        except KeyboardInterrupt:


 

            logger.info("Scheduler stopped by user.")



 




 

if __name__ == "__main__":


 

    # Example: Run every 5 minutes "*/5 * * * *"


 

    # Wait, for testing let's do every minute "* * * * *"


 

    cron = "* * * * *"


 

   


 

    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


 

    cmd = "python main_pipeline.py"


 

   


 

    scheduler = SimpleCronScheduler(cron_expr=cron, command=cmd, cwd=BASE_DIR)


 

    scheduler.start()



 

