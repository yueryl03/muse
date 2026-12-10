"""Nano Banana 3 layer decomposition via the v1beta Interactions API."""

import base64
import io
import math

import httpx
from PIL import Image

from app.image_types import GenerationError, ImageResult
from app.layers import png

MODEL = "gemini-nano-banana-3"
PROMPT = (
    "Split this product photograph into exactly three registered full-canvas PNG layers "
    "at the original positions and scale. Return them in bottom-to-top order. First, "
    "the clean inpainted background. Second, the hero product body on transparency. "
    "Third, its labeling, lettering and details on transparency. Preserve its identity "
    "and lighting. The layers should reconstruct the original when composited."
)
RATIOS = ("1:1", "2:3", "3:2", "3:4", "4:3", "4:5", "5:4", "9:16", "16:9", "21:9",
          "1:4", "4:1", "1:8", "8:1")


def decompose(data: bytes, mime_type: str, key: str) -> ImageResult:
    with Image.open(io.BytesIO(data)) as source:
        width, height = source.size
        if source.getexif().get(274) in (5, 6, 7, 8):
            width, height = height, width

    def distance(ratio: str) -> float:
        w, h = map(int, ratio.split(":"))
        return abs(math.log((w / h) / (width / height)))

    payload = {
        "model": MODEL,
        "input": [
            {"type": "image", "mime_type": mime_type, "data": base64.b64encode(data).decode("ascii")},
            {"type": "text", "text": PROMPT},
        ],
        "generation_config": {"thinking_level": "medium"},
        "response_format": {"type": "image", "aspect_ratio": min(RATIOS, key=distance),
                            "mime_type": "image/png", "image_size": "2K"},
    }
    try:
        response = httpx.post(
            "https://generativelanguage.googleapis.com/v1beta/interactions",
            headers={"x-goog-api-key": key, "Api-Revision": "2026-05-20"},
            json=payload, timeout=360,
        )
        response.raise_for_status()
    except httpx.TimeoutException as exc:
        raise GenerationError("Nano Banana 3 timed out.", timed_out=True) from exc
    except httpx.HTTPStatusError as exc:
        raise GenerationError(f"Gemini rejected the layer request (HTTP {exc.response.status_code}).") from exc
    except httpx.HTTPError as exc:
        raise GenerationError("Gemini could not be reached.") from exc

    try:
        body = response.json()
        blocks = [part for step in body["steps"] if step["type"] == "model_output"
                  for part in step["content"] if part["type"] == "image"]
        if len(blocks) != 3:
            raise ValueError("Expected three layers.")
        layers = []
        canvas = None
        for name, block in zip(("Background", "Product", "Details"), blocks):
            raw = base64.b64decode(block["data"], validate=True)
            with Image.open(io.BytesIO(raw)) as layer:
                if layer.format != "PNG" or layer.width * layer.height > 16_000_000:
                    raise ValueError("Invalid raster layer.")
                rgba = layer.convert("RGBA")
            if canvas is None:
                canvas = Image.new("RGBA", rgba.size)
            elif rgba.size != canvas.size or rgba.getchannel("A").getextrema() in {(255, 255), (0, 0)}:
                raise ValueError("Unregistered or opaque foreground.")
            canvas.alpha_composite(rgba)
            layers.append((name, raw))
        return ImageResult(png(canvas), "image/png", canvas.width, canvas.height, "live",
                           None, "unknown", body.get("id"), layers=layers)
    except (KeyError, TypeError, ValueError, OSError, Image.DecompressionBombError) as exc:
        raise GenerationError("Gemini did not return three aligned PNG layers with transparent foregrounds.") from exc
