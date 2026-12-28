"""A tiny stock service on your own computer, and your code asking it. Run: python main.py"""

import json
import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import httpx

from stock import ask_stock


class StockService(BaseHTTPRequestHandler):
    def do_GET(self):
        print(f"service got: GET {self.path}")
        body = json.dumps({"in_stock": 14}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


server = HTTPServer(("127.0.0.1", 0), StockService)
threading.Thread(target=server.serve_forever, daemon=True).start()

# A real key would be set outside the code. This practice service accepts anything.
key = os.environ.get("STOCK_API_KEY", "practice")

with httpx.Client(base_url=f"http://127.0.0.1:{server.server_port}", trust_env=False) as client:
    print("you got:", ask_stock(client, "inner-tube", key), "in stock")

server.shutdown()
