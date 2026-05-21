#user_lifecycle.py

#security/user_lifecycle C:\Users\nune.TRN\Documents\enterorise_piepline\security\auth.py

import os


 

import json


 

from datetime import datetime, timedelta


 

import logging



 




 

logging.basicConfig(level=logging.INFO)


 

logger = logging.getLogger("UserLifecycle")



 




 

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


 

USERS_FILE = os.path.join(BASE_DIR, "config", "users.json")



 




 

def load_users():


 

    if os.path.exists(USERS_FILE):


 

        with open(USERS_FILE, 'r') as f:


 

            return json.load(f).get('users', [])


 

    return []



 




 

def save_users(users_list):


 

    with open(USERS_FILE, 'w') as f:


 

        json.dump({"users": users_list}, f, indent=2)



 




 

def disable_inactive_users(days_inactive=30):


 

    """


 

    Checks user last_login timestamp and disables users inactive for more than `days_inactive`.


 

    """


 

    users = load_users()


 

    now = datetime.now()


 

    modified = False



 




 

    for user in users:


 

        # If user has no last_login, assume they just got created or need to login


 

        last_login_str = user.get("last_login")


 

        if last_login_str:


 

            try:


 

                last_login = datetime.fromisoformat(last_login_str)


 

                if (now - last_login) > timedelta(days=days_inactive):


 

                    if user.get("status") != "inactive":


 

                        user["status"] = "inactive"


 

                        logger.info(f"User {user.get('username')} disabled due to inactivity.")


 

                        modified = True


 

            except ValueError:


 

                logger.error(f"Invalid last_login format for {user.get('username')}: {last_login_str}")



 




 

    if modified:


 

        save_users(users)


 

        logger.info("Updated users.json with disabled users.")


 

    else:


 

        logger.info("No inactive users found to disable.")



 




 

if __name__ == "__main__":


 

    disable_inactive_users()



 

