 #auth.py

#security/auth.py


 

import logging


 

import json


 

import sqlite3


 

import os


 

import hashlib


 

import secrets


 

import base64


 

import hmac


 

import time


 

from datetime import datetime


 

from config.config_load import config



 




 

logger = logging.getLogger(__name__)


 

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


 

USERS_FILE = os.path.join(BASE_DIR, "config", "users.json")



 




 

class AuthManager:


 

    """


 

    Handles Authentication, API Keys, MFA, and RBAC.


 

    """


 

    def __init__(self):


 

        self.users = self._load_users()


 

        self.jwt_secret = self._load_or_create_jwt_secret()



 




 

    def _load_or_create_jwt_secret(self):


 

        secret_file = os.path.join(BASE_DIR, "config", "jwt_secret.key")


 

        if os.path.exists(secret_file):


 

            with open(secret_file, "r") as f:


 

                return f.read().strip()


 

        else:


 

            secret = secrets.token_urlsafe(32)


 

            with open(secret_file, "w") as f:


 

                f.write(secret)


 

            return secret



 




 

    def _base64url_encode(self, data: bytes) -> str:


 

        return base64.urlsafe_b64encode(data).rstrip(b'=').decode('ascii')



 




 

    def _base64url_decode(self, data: str) -> bytes:


 

        padding = '=' * (4 - (len(data) % 4))


 

        return base64.urlsafe_b64decode(data + padding)



 




 

    def generate_jwt(self, username: str, expires_in: int = 3600) -> str:


 

        """Generates a standard JWT token for the user (TS-24)."""


 

        header = {"alg": "HS256", "typ": "JWT"}


 

        payload = {


 

            "sub": username,


 

            "iat": int(time.time()),


 

            "exp": int(time.time()) + expires_in


 

        }


 

       


 

        b64_header = self._base64url_encode(json.dumps(header).encode('utf-8'))


 

        b64_payload = self._base64url_encode(json.dumps(payload).encode('utf-8'))


 

       


 

        signature_input = f"{b64_header}.{b64_payload}".encode('utf-8')


 

        signature = hmac.new(self.jwt_secret.encode('utf-8'), signature_input, hashlib.sha256).digest()


 

        b64_signature = self._base64url_encode(signature)


 

       


 

        return f"{b64_header}.{b64_payload}.{b64_signature}"



 




 

    def verify_jwt(self, token: str) -> str:


 

        """Verifies a JWT token and returns the username if valid. Returns None otherwise."""


 

        try:


 

            parts = token.split('.')


 

            if len(parts) != 3:


 

                return None


 

               


 

            b64_header, b64_payload, b64_signature = parts


 

           


 

            # Verify signature


 

            signature_input = f"{b64_header}.{b64_payload}".encode('utf-8')


 

            expected_sig = hmac.new(self.jwt_secret.encode('utf-8'), signature_input, hashlib.sha256).digest()


 

            if not hmac.compare_digest(self._base64url_encode(expected_sig), b64_signature):


 

                return None


 

               


 

            payload = json.loads(self._base64url_decode(b64_payload).decode('utf-8'))


 

           


 

            if payload.get("exp", 0) < int(time.time()):


 

                logger.warning("JWT token expired")


 

                return None


 

               


 

            username = payload.get("sub")


 

            if username in self.users and self.users[username].get("status") != "inactive":


 

                return username


 

               


 

        except Exception as e:


 

            logger.error(f"JWT verification failed: {e}")


 

           


 

        return None



 




 

    def _load_users(self):


 

        if os.path.exists(USERS_FILE):


 

            try:


 

                with open(USERS_FILE, 'r') as f:


 

                    data = json.load(f)


 

                    # Convert to dict keyed by username for quick lookup


 

                    return {u['username']: u for u in data.get('users', [])}


 

            except Exception as e:


 

                logger.error(f"Failed to load users: {e}")


 

        return {}


 

       


 

    def _save_users(self):


 

        try:


 

            with open(USERS_FILE, 'w') as f:


 

                json.dump({"users": list(self.users.values())}, f, indent=2)


 

        except Exception as e:


 

            logger.error(f"Failed to save users: {e}")



 




 

    def authenticate(self, username, password):


 

        user = self.users.get(username)


 

        if user:


 

            # Check if user is active


 

            if user.get("status") == "inactive":


 

                logger.warning(f"Authentication failed: User {username} is inactive.")


 

                return False


 

               


 

            # US-011: Check lockout status


 

            lockout_until = user.get("lockout_until", 0)


 

            if lockout_until > time.time():


 

                logger.warning(f"Authentication rejected: User {username} is locked out until {datetime.fromtimestamp(lockout_until)}.")


 

                return False


 

               


 

            password_hash = hashlib.sha256(password.encode()).hexdigest()


 

            if user.get("password_hash") == password_hash:


 

                logger.info(f"User {username} authenticated successfully.")


 

               


 

                # Reset failed attempts


 

                user["failed_attempts"] = 0


 

                user["lockout_until"] = 0


 

                self._save_users()


 

               


 

                return True


 

               


 

            # US-011: Increment failed attempts


 

            failed_attempts = user.get("failed_attempts", 0) + 1


 

            user["failed_attempts"] = failed_attempts


 

            logger.warning(f"Invalid password for {username}. Failed attempts: {failed_attempts}")


 

           


 

            if failed_attempts >= 5:


 

                user["lockout_until"] = int(time.time()) + 300 # Lockout for 5 minutes


 

                logger.warning(f"User {username} locked out for 5 minutes due to repeated failures.")


 

               


 

            self._save_users()


 

               


 

        logger.warning(f"Authentication failed for user {username}")


 

        return False



 




 

    def log_audit_action(self, username: str, action: str, status: str, details: str = ""):


 

        """US-012: Logs an immutable user action audit trail."""


 

        db_path = os.path.join(BASE_DIR, "pipeline_metadata.db")


 

        try:


 

            with sqlite3.connect(db_path) as conn:


 

                cursor = conn.cursor()


 

                cursor.execute('''


 

                    CREATE TABLE IF NOT EXISTS audit_trail (


 

                        id INTEGER PRIMARY KEY AUTOINCREMENT,


 

                        timestamp TEXT,


 

                        username TEXT,


 

                        action TEXT,


 

                        status TEXT,


 

                        details TEXT


 

                    )


 

                ''')


 

                cursor.execute('''


 

                    INSERT INTO audit_trail (timestamp, username, action, status, details)


 

                    VALUES (?, ?, ?, ?, ?)


 

                ''', (datetime.utcnow().isoformat(), username, action, status, details))


 

                conn.commit()


 

        except Exception as e:


 

            logger.error(f"Failed to write audit log: {e}")



 




 

    def authenticate_api_key(self, api_key):


 

        """Authenticates using an API key (TS-02)."""


 

        key_hash = hashlib.sha256(api_key.encode()).hexdigest()


 

        for username, user in self.users.items():


 

            if user.get("api_key_hash") == key_hash:


 

                if user.get("status") == "inactive":


 

                    return None


 

                logger.info(f"API Key authentication successful for user {username}.")


 

                return username


 

        logger.warning("API Key authentication failed.")


 

        return None



 




 

    def generate_api_key(self, username):


 

        """Generates a new API key and stores its SHA-256 hash (TS-27)."""


 

        if username not in self.users:


 

            return None


 

           


 

        api_key = secrets.token_urlsafe(32)


 

        key_hash = hashlib.sha256(api_key.encode()).hexdigest()


 

       


 

        self.users[username]["api_key_hash"] = key_hash


 

        self._save_users()


 

        logger.info(f"Generated new API key for user {username}.")


 

        return api_key



 




 

    def authorize(self, username, action):


 

        """Validates if user has permission for the action based on RBAC (TS-25)."""


 

        user = self.users.get(username)


 

        if not user:


 

            return False


 

           


 

        role = user.get('role', '').lower()


 

        if role == 'admin':


 

            return True # Admins can do anything


 

           


 

        # Example RBAC


 

        role_permissions = {


 

            "data engineer": ["run_pipeline", "view_dashboard", "correct_data"],


 

            "data analyst": ["view_dashboard"]


 

        }


 

       


 

        allowed_actions = role_permissions.get(role, [])


 

        if action in allowed_actions:


 

            return True


 

           


 

        logger.warning(f"User {username} with role {role} unauthorized for action {action}")


 

        return False



 




 

    def setup_mfa(self, username):


 

        """Mock MFA setup configuration (TS-44)."""


 

        if username in self.users:


 

            self.users[username]["mfa_enabled"] = True


 

            self.users[username]["mfa_secret"] = secrets.token_urlsafe(16) # Mock TOTP secret


 

            self._save_users()


 

            logger.info(f"MFA configured for user {username}.")


 

            return self.users[username]["mfa_secret"]


 

        return None



 

 