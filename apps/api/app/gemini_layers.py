"""Registered raster layers from Nano Banana 3 through Google or OpenRouter."""

import base64
import io
import math

import httpx
from PIL import Image

from app.config import Settings
from app.image_types import GenerationError, ImageResult, reported_cost
from app.layers import png

MODEL = "gemini-nano-banana-3"
OPENROUTER_MODEL = "google/gemini-nano-banana-3"
PROMPT = (
    "Split this product photograph into exactly three registered full-canvas PNG layers "
    "at the original positions and scale. Return them in bottom-to-top order. First, "
    "the clean inpainted background. Second, the hero product body on transparency. "
    "Third, its labeling, lettering and details on transparency. Preserve its identity "
    "and lighting. The layers should reconstruct the original when composited."
)
RATIOS = ("1:1", "2:3", "3:2", "3:4", "4:3", "4:5", "5:4", "9:16", "16:9", "21:9",
          "1:4", "4:1", "1:8", "8:1")


def layer_provider(settings: Settings) -> str | None:
    if settings.mode != "live":
        return None
    if settings.openrouter_layer_api_key.strip():
        return "OpenRouter"
    if settings.gemini_api_key.strip():
        return "Google Gemini"
    if settings.openrouter_api_key.strip():
        return "OpenRouter"
    return None


def _aspect_ratio(data: bytes) -> str:
    with Image.open(io.BytesIO(data)) as source:
        width, height = source.size
        if source.getexif().get(274) in (5, 6, 7, 8):
            width, height = height, width

    def distance(ratio: str) -> float:
        w, h = map(int, ratio.split(":"))
        return abs(math.log((w / h) / (width / height)))

    return min(RATIOS, key=distance)


def decompose(data: bytes, mime_type: str, key: str) -> ImageResult:
    payload = {
        "model": MODEL,
        "input": [
            {"type": "image", "mime_type": mime_type, "data": base64.b64encode(data).decode("ascii")},
            {"type": "text", "text": PROMPT},
        ],
        "generation_config": {"thinking_level": "medium"},
        "response_format": {"type": "image", "aspect_ratio": _aspect_ratio(data),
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
        return _compose([block["data"] for block in blocks], body.get("id"))
    except (KeyError, TypeError, ValueError, OSError, Image.DecompressionBombError) as exc:
        raise GenerationError("Gemini did not return three aligned PNG layers with transparent foregrounds.") from exc


def decompose_openrouter(data: bytes, mime_type: str, key: str) -> ImageResult:
    source_url = f"data:{mime_type};base64,{base64.b64encode(data).decode('ascii')}"
    payload = {
        "model": OPENROUTER_MODEL,
        "messages": [{"role": "user", "content": [
            {"type": "image_url", "image_url": {"url": source_url}},
            {"type": "text", "text": PROMPT},
        ]}],
        "modalities": ["image", "text"],
        "image_config": {"aspect_ratio": _aspect_ratio(data), "image_size": "2K"},
        "reasoning": {"effort": "medium"},
    }
    try:
        response = httpx.post("https://openrouter.ai/api/v1/chat/completions",
                              headers={"Authorization": f"Bearer {key}"}, json=payload, timeout=360)
        response.raise_for_status()
    except httpx.TimeoutException as exc:
        raise GenerationError("OpenRouter timed out during layer separation.", timed_out=True) from exc
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        raise GenerationError(f"OpenRouter rejected the layer request (HTTP {status}).", code=str(status)) from exc
    except httpx.HTTPError as exc:
        raise GenerationError("OpenRouter could not be reached.") from exc

    body = {}
    try:
        body = response.json()
        images = body["choices"][0]["message"]["images"]
        encoded = []
        for image in images:
            header, raw = image["image_url"]["url"].split(",", 1)
            if not header.startswith("data:image/") or not header.endswith(";base64"):
                raise ValueError("Invalid image data URL.")
            encoded.append(raw)
        result = _compose(encoded, body.get("id"))
    except (KeyError, IndexError, AttributeError, TypeError, ValueError, OSError, Image.DecompressionBombError) as exc:
        error = GenerationError("OpenRouter did not return three aligned layers with transparent foregrounds.")
        if isinstance(body, dict):
            error.cost_usd, _ = reported_cost(body)
            error.provider_request_id = body.get("id")
        raise error from exc
    result.cost_usd, result.cost_source = reported_cost(body)
    return result


def _compose(encoded: list[str], request_id: str | None) -> ImageResult:
    if len(encoded) != 3:
        raise ValueError("Expected three layers.")
    layers = []
    canvas = None
    for name, data in zip(("Background", "Product", "Details"), encoded):
        raw = base64.b64decode(data, validate=True)
        with Image.open(io.BytesIO(raw)) as layer:
            if layer.format not in {"PNG", "JPEG", "WEBP"} or layer.width * layer.height > 16_000_000:
                raise ValueError("Invalid raster layer.")
            rgba = layer.convert("RGBA")
            if layer.format != "PNG":
                raw = png(rgba)
        if canvas is None:
            canvas = Image.new("RGBA", rgba.size)
        elif rgba.size != canvas.size or rgba.getchannel("A").getextrema() in {(255, 255), (0, 0)}:
            raise ValueError("Unregistered or opaque foreground.")
        canvas.alpha_composite(rgba)
        layers.append((name, raw))
    return ImageResult(png(canvas), "image/png", canvas.width, canvas.height, "live",
                       None, "unknown", request_id, layers=layers)
