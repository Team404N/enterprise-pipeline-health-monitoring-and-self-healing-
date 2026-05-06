import os
import json
import hashlib
from http.server import SimpleHTTPRequestHandler, HTTPServer
import base64
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("AuthServer")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USERS_FILE = os.path.join(BASE_DIR, "config", "users.json")

def load_users():
    if os.path.exists(USERS_FILE):
        with open(USERS_FILE, 'r') as f:
            return json.load(f).get('users', [])
    return []

class AuthHTTPRequestHandler(SimpleHTTPRequestHandler):
    def do_HEAD(self):
        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()

    def do_AUTHHEAD(self):
        self.send_response(401)
        self.send_header('WWW-Authenticate', 'Basic realm="Pipeline Dashboard"')
        self.send_header('Content-type', 'text/html')
        self.end_headers()

    def do_GET(self):
        auth_header = self.headers.get('Authorization')
        if not auth_header:
            self.do_AUTHHEAD()
            self.wfile.write(b'no auth header received')
            return
            
        elif auth_header.startswith('Basic '):
            encoded = auth_header.split(' ')[1]
            decoded = base64.b64decode(encoded).decode('utf-8')
            username, password = decoded.split(':', 1)
            
            users = load_users()
            password_hash = hashlib.sha256(password.encode()).hexdigest()
            
            authenticated_user = next((u for u in users if u['username'] == username and u['password_hash'] == password_hash), None)
            
            if authenticated_user:
                logger.info(f"User '{username}' authenticated successfully with role '{authenticated_user['role']}'")
                # Serve the dashboard
                if self.path == '/':
                    self.path = '/dashboard.html'
                
                # We need to change directory temporarily to serve files correctly
                os.chdir(BASE_DIR)
                return SimpleHTTPRequestHandler.do_GET(self)
            else:
                self.do_AUTHHEAD()
                self.wfile.write(b'not authenticated')
                return
        else:
            self.do_AUTHHEAD()
            self.wfile.write(b'not authenticated')

def run_server(port=8000):
    server_address = ('', port)
    httpd = HTTPServer(server_address, AuthHTTPRequestHandler)
    logger.info(f"Starting Auth Server on port {port}...")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    httpd.server_close()
    logger.info("Server stopped.")

if __name__ == '__main__':
    run_server()
