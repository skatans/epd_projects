#!/usr/bin/python3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote
from pathlib import Path
from PIL import Image
import io
import json
import os
import sys

PORT = 8080
APP_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = APP_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def load_image(path):
    image = Image.open(path)
    return image.convert("RGB")

# creates the preview image from the combined or black/red images
def make_preview(combined=None, black=None, red=None, width=800, height=480):
    result = Image.new("RGB", (width, height), "white")

    if combined is not None:
        combined = combined.convert("RGB").resize((width, height), Image.Resampling.LANCZOS)
        result.paste(combined)
        return result

    if black is not None:
        black = black.convert("L").resize((width, height), Image.Resampling.NEAREST)
        for y in range(height):
            for x in range(width):
                if black.getpixel((x, y)) < 128:
                    result.putpixel((x, y), (0, 0, 0))

    if red is not None:
        red = red.convert("L").resize((width, height), Image.Resampling.NEAREST)
        for y in range(height):
            for x in range(width):
                if red.getpixel((x, y)) < 128:
                    result.putpixel((x, y), (220, 35, 35))

    return result

# HTTP request handler for the preview server
class PreviewHandler(BaseHTTPRequestHandler):
    def send_json(self, payload, status=200):
        data = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = self.path.split("?", 1)[0]

        if path == "/":
            content = (APP_DIR / "index.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
            return

        if path == "/style.css":
            content = (APP_DIR / "style.css").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/css")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
            return

        if path.startswith("/uploads/"):
            filename = unquote(path[len("/uploads/"):])
            image_path = UPLOAD_DIR / Path(filename).name
            if image_path.exists():
                content = image_path.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "image/png")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(content)))
                self.end_headers()
                self.wfile.write(content)
                return

        self.send_json({"error": "Not found"}, 404)

    def do_POST(self):
        if self.path == "/api/publish":
            content_length = int(self.headers.get("Content-Length", "0"))
            try:
                payload = json.loads(self.rfile.read(content_length).decode("utf-8"))
                width = int(payload.get("width", 800))
                height = int(payload.get("height", 480))

                def decode_image(field):
                    value = payload.get(field)
                    if not value:
                        return None
                    if "," in value:
                        value = value.split(",", 1)[1]
                    import base64
                    return Image.open(io.BytesIO(base64.b64decode(value))).convert("RGB")

                result = make_preview(
                    combined=decode_image("combined"),
                    black=decode_image("black"),
                    red=decode_image("red"),
                    width=width,
                    height=height,
                )
                preview_path = UPLOAD_DIR / "preview.png"
                result.save(preview_path)
                self.send_json({"preview": "/uploads/preview.png", "width": width, "height": height})
                return
            except Exception as error:
                self.send_json({"error": str(error)}, 400)
                return

        self.send_json({"error": "Not found"}, 404)

    def log_message(self, message_format, *args):
        print("%s - %s" % (self.address_string(), message_format % args))


if __name__ == "__main__":
    try:
        server = ThreadingHTTPServer(("0.0.0.0", PORT), PreviewHandler)
    except OSError as error:
        if getattr(error, "errno", None) == 98:
            print("Preview server is already running at http://localhost:%d" % PORT)
            raise SystemExit(0)
        raise

    print("E-Ink preview: http://localhost:%d" % PORT)
    print("Uploads: %s" % UPLOAD_DIR)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
