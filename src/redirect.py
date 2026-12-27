"""Keep the original local UI address pointing to the dashboard."""
from http.server import BaseHTTPRequestHandler, HTTPServer


class Redirect(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(302)
        self.send_header("Location", "http://127.0.0.1:8000/")
        self.end_headers()


if __name__ == "__main__":
    HTTPServer(("127.0.0.1", 8501), Redirect).serve_forever()
