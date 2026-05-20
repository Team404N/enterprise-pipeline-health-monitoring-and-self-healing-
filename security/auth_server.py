#security/auth_server.py


 

import os


 

import json


 

import hashlib


 

from http.server import SimpleHTTPRequestHandler, HTTPServer


 

import base64


 

import logging


 

import sqlite3


 

import urllib.parse


 

from security.auth import AuthManager



 




 

logging.basicConfig(level=logging.INFO)


 

logger = logging.getLogger("AuthServer")



 




 

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


 

auth_manager = AuthManager()



 




 

class AuthHTTPRequestHandler(SimpleHTTPRequestHandler):


 

    def check_auth(self):


 

        auth_header = self.headers.get('Authorization')


 

        if not auth_header:


 

            return None


 

           


 

        if auth_header.startswith('Basic '):


 

            encoded = auth_header.split(' ')[1]


 

            try:


 

                decoded = base64.b64decode(encoded).decode('utf-8')


 

                username, password = decoded.split(':', 1)


 

                if auth_manager.authenticate(username, password):


 

                    return username


 

            except Exception as e:


 

                logger.error(f"Basic Auth decode failed: {e}")


 

               


 

        elif auth_header.startswith('Bearer '):


 

            token = auth_header.split(' ')[1]


 

           


 

            # Check if it's a JWT token (3 parts separated by dots)


 

            if token.count('.') == 2:


 

                username = auth_manager.verify_jwt(token)


 

                if username:


 

                    return username


 

                   


 

            # Fallback to API Key authentication


 

            return auth_manager.authenticate_api_key(token)


 

           


 

        return None



 




 

    def do_AUTHHEAD(self):


 

        self.send_response(401)


 

        self.send_header('WWW-Authenticate', 'Basic realm="Pipeline Dashboard"')


 

        self.send_header('Content-type', 'application/json')


 

        self.end_headers()



 




 

    def do_GET(self):


 

        parsed_url = urllib.parse.urlparse(self.path)


 

        path = parsed_url.path


 

       


 

        username = self.check_auth()


 

        if not username:


 

            self.do_AUTHHEAD()


 

            self.wfile.write(b'{"error": "Not authenticated"}')


 

            return



 




 

        if path == '/api/users':


 

            if not auth_manager.authorize(username, 'admin'):


 

                self.send_response(403)


 

                self.end_headers()


 

                return


 

            self.send_response(200)


 

            self.send_header('Content-type', 'application/json')


 

            self.end_headers()


 

            safe_users = [{k: v for k, v in u.items() if 'hash' not in k} for u in auth_manager.users.values()]


 

            self.wfile.write(json.dumps(safe_users).encode())


 

            auth_manager.log_audit_action(username, "VIEW_USERS", "SUCCESS")


 

            return


 

           


 

        if path == '/api/data':


 

            # US-017: REST API to query processed data


 

            query_params = urllib.parse.parse_qs(parsed_url.query)


 

            table_name = query_params.get('table', [''])[0]


 

            limit = query_params.get('limit', ['100'])[0]


 

           


 

            if not table_name:


 

                self.send_response(400)


 

                self.end_headers()


 

                self.wfile.write(b'{"error": "Missing table parameter"}')


 

                return


 

               


 

            try:


 

                db_path = os.path.join(BASE_DIR, "data", "target_db.sqlite")


 

                with sqlite3.connect(db_path) as conn:


 

                    # Protect against SQL Injection by validating table exists


 

                    cursor = conn.cursor()


 

                    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table_name,))


 

                    if not cursor.fetchone():


 

                        self.send_response(404)


 

                        self.end_headers()


 

                        self.wfile.write(b'{"error": "Table not found"}')


 

                        return


 

                   


 

                    try:


 

                        limit_val = int(limit)


 

                    except:


 

                        limit_val = 100


 

                       


 

                    conn.row_factory = sqlite3.Row


 

                    cursor = conn.cursor()


 

                    cursor.execute(f"SELECT * FROM {table_name} LIMIT ?", (limit_val,))


 

                    rows = [dict(row) for row in cursor.fetchall()]


 

                   


 

                    self.send_response(200)


 

                    self.send_header('Content-type', 'application/json')


 

                    self.end_headers()


 

                    self.wfile.write(json.dumps(rows).encode())


 

                    auth_manager.log_audit_action(username, "QUERY_DATA", "SUCCESS", f"table={table_name}, limit={limit_val}")


 

                    return


 

            except Exception as e:


 

                logger.error(f"Error querying data: {e}")


 

                self.send_response(500)


 

                self.end_headers()


 

                return



 




 

        # Serve the dashboard


 

        if path == '/' or path == '/dashboard':


 

            path = '/dashboard.html'


 

            self.path = path


 

       


 

        os.chdir(BASE_DIR)


 

        return SimpleHTTPRequestHandler.do_GET(self)



 




 

    def do_POST(self):


 

        content_length = int(self.headers['Content-Length'])


 

        post_data = self.rfile.read(content_length)



 




 

        if self.path == '/api/token':


 

            try:


 

                data = json.loads(post_data.decode('utf-8'))


 

                username = data.get('username')


 

                password = data.get('password')


 

                if auth_manager.authenticate(username, password):


 

                    token = auth_manager.generate_jwt(username)


 

                    self.send_response(200)


 

                    self.send_header('Content-type', 'application/json')


 

                    self.end_headers()


 

                    self.wfile.write(json.dumps({"token": token}).encode())


 

                    auth_manager.log_audit_action(username, "LOGIN", "SUCCESS")


 

                else:


 

                    self.send_response(401)


 

                    self.end_headers()


 

                    self.wfile.write(b'{"error": "Invalid credentials"}')


 

                    auth_manager.log_audit_action(username or "unknown", "LOGIN", "FAILED")


 

            except Exception as e:


 

                self.send_response(500)


 

                self.end_headers()


 

            return



 




 

        username = self.check_auth()


 

        if not username:


 

            self.do_AUTHHEAD()


 

            self.wfile.write(b'{"error": "Not authenticated"}')


 

            return



 




 

        if self.path == '/api/users':


 

            if not auth_manager.authorize(username, 'admin'):


 

                self.send_response(403)


 

                self.end_headers()


 

                return


 

            try:


 

                data = json.loads(post_data.decode('utf-8'))


 

                new_user = data.get('username')


 

                if new_user and new_user not in auth_manager.users:


 

                    auth_manager.users[new_user] = {


 

                        "username": new_user,


 

                        "password_hash": hashlib.sha256(data.get('password', 'default').encode()).hexdigest(),


 

                        "role": data.get('role', 'viewer'),


 

                        "status": "active"


 

                    }


 

                    auth_manager._save_users()


 

                    self.send_response(201)


 

                    self.end_headers()


 

                    self.wfile.write(b'{"message": "User created"}')


 

                    auth_manager.log_audit_action(username, "CREATE_USER", "SUCCESS", f"created={new_user}")


 

                else:


 

                    self.send_response(400)


 

                    self.end_headers()


 

                    auth_manager.log_audit_action(username, "CREATE_USER", "FAILED", f"user={new_user} already exists")


 

            except Exception as e:


 

                self.send_response(500)


 

                self.end_headers()



 




 

        elif self.path == '/api/corrections':


 

            if not auth_manager.authorize(username, 'correct_data') and not auth_manager.authorize(username, 'admin'):


 

                self.send_response(403)


 

                self.end_headers()


 

                return


 

            try:


 

                # TS-31: Bulk correction / re-upload logic placeholder


 

                data = json.loads(post_data.decode('utf-8'))


 

                logger.info(f"Received corrections from user {username}: {len(data)} records")


 

                corrections_dir = os.path.join(BASE_DIR, "data", "corrections")


 

                os.makedirs(corrections_dir, exist_ok=True)


 

                with open(os.path.join(corrections_dir, "pending_corrections.json"), "w") as f:


 

                    json.dump(data, f)


 

               


 

                self.send_response(200)


 

                self.end_headers()


 

                self.wfile.write(b'{"message": "Corrections accepted for processing"}')


 

                auth_manager.log_audit_action(username, "BULK_CORRECTIONS", "SUCCESS", f"records={len(data)}")


 

            except Exception as e:


 

                self.send_response(500)


 

                self.end_headers()



 




 

def run_server(port=8000):


 

    server_address = ('', port)


 

    httpd = HTTPServer(server_address, AuthHTTPRequestHandler)


 

    logger.info(f"Starting API/Auth Server on port {port}...")


 

    try:


 

        httpd.serve_forever()


 

    except KeyboardInterrupt:


 

        pass


 

    httpd.server_close()


 

    logger.info("Server stopped.")



 




 

if __name__ == '__main__':


 

    run_server()



 

