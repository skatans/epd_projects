#!/usr/bin/python3
"""Direct Python publishing API for the general E-Ink browser preview."""

import base64
import io
import json
import urllib.request


SERVER_URL = "http://localhost:8080"


def _encode_image(image):
    if image is None:
        return None
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    data = base64.b64encode(buffer.getvalue()).decode("ascii")
    return "data:image/png;base64," + data


def publish(combined=None, black=None, red=None, width=None, height=None):
    """Publish PIL images to the browser preview.

    Pass a final combined RGB image, or pass separate black/red PIL images.
    Width and height default to the first image's size.
    """
    source = combined or black or red
    if source is None:
        raise ValueError("Pass combined=, black=, or red=")

    if width is None:
        width = source.width
    if height is None:
        height = source.height

    payload = {
        "width": width,
        "height": height,
        "combined": _encode_image(combined),
        "black": _encode_image(black),
        "red": _encode_image(red),
    }

    request = urllib.request.Request(
        SERVER_URL + "/api/publish",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    with urllib.request.urlopen(request, timeout=5) as response:
        return json.loads(response.read().decode("utf-8"))
