#!/usr/bin/env python3
import json
from http.server import HTTPServer, BaseHTTPRequestHandler

# Sample tasks list
tasks = [
    {"id": "1", "description": "test"}
]

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/tasks':
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(tasks).encode())
        elif self.path.startswith('/tasks/'):
            # Extract ID
            try:
                task_id = self.path.split('/')[2]
                task = next((t for t in tasks if t["id"] == task_id), None)
                if task:
                    self.send_response(200)
                    self.send_header('Content-Type', 'application/json')
                    self.end_headers()
                    self.wfile.write(json.dumps(task).encode())
                else:
                    self.send_response(404)
                    self.end_headers()
            except Exception as e:
                self.send_response(500)
                self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()

if __name__ == '__main__':
    server = HTTPServer(('127.0.0.1', 8080), Handler)
    server.serve_forever()