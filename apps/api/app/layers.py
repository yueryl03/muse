"""Registered raster layers. Storage keys always come from the saved asset."""

import io
from math import cos, pi
from typing import Annotated, Literal

from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageOps, ImageStat
from pydantic import BaseModel, Field

from app.models import Asset
from app.storage import LocalStorage


class LayerStyle(BaseModel):
    visible: bool = True
    color: str | None = Field(default=None, pattern=r"^#[0-9a-fA-F]{6}$")
    texture: Literal["original", "linen", "brushed"] = "original"


class LayerEdit(BaseModel):
    styles: list[LayerStyle] = Field(min_length=1, max_length=6)


Coordinate = Annotated[float, Field(ge=0, le=1, allow_inf_nan=False)]


class Cutout(BaseModel):
    points: list[tuple[Coordinate, Coordinate]] = Field(min_length=3, max_length=128)


def items_for(asset: Asset) -> list[dict]:
    if asset.layer_stack:
        return asset.layer_stack["items"]
    return [{"name": "Image", "key": asset.storage_key, **LayerStyle().model_dump()}]


def png(image: Image.Image) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def read_layer(storage: LocalStorage, key: str, size: tuple[int, int] | None = None) -> Image.Image:
    with Image.open(storage.path_for(key)) as image:
        ImageOps.exif_transpose(image, in_place=True)
        if size is not None and image.size != size:
            image = image.resize(size, Image.Resampling.LANCZOS, reducing_gap=3)
        return image.convert("RGBA")


def cut_product(image: Image.Image, outline: Cutout) -> list[Image.Image]:
    width, height = image.size
    points = [(round(x * (width - 1)), round(y * (height - 1))) for x, y in outline.points]
    mask = Image.new("L", image.size)
    ImageDraw.Draw(mask).polygon(points, fill=255)
    area = abs(sum(x * v - u * y for (x, y), (u, v) in zip(points, points[1:] + points[:1])))
    if area < 1 or mask.getextrema() != (0, 255):
        raise ValueError("Outline part of the image with at least three distinct corners.")
    background, product = image.copy(), image.copy()
    alpha = image.getchannel("A")
    background.putalpha(ImageChops.multiply(alpha, ImageOps.invert(mask)))
    product.putalpha(ImageChops.multiply(alpha, mask))
    return [background, product]


def apply_style(image: Image.Image, style: LayerStyle, scale: float) -> Image.Image:
    if not style.color and style.texture == "original":
        return image
    rgb = image.convert("RGB")
    if style.color:
        tint = ImageColor.getrgb(style.color)
        luminance = ImageOps.grayscale(rgb)
        alpha = image.getchannel("A")
        if not alpha.getbbox():
            return image
        middle = ImageStat.Stat(luminance, mask=alpha).median[0]
        channels = [luminance.point([max(0, min(255, round(tone + (v - middle) * 0.75)))
                                     for v in range(256)]) for tone in tint]
        rgb = Image.merge("RGB", channels)
    if style.texture != "original":
        # Tile a small, deterministic weave or directional grain at both render sizes.
        period = max(3, round(10 * scale))
        tile = Image.new("L", (period, period))
        for y in range(period):
            for x in range(period):
                grain = cos(2 * pi * y / period)
                if style.texture == "linen":
                    grain = (grain + cos(2 * pi * x / period)) / 2
                tile.putpixel((x, y), round(128 + 17 * grain))
        # Pillow expands a single patterned tile exponentially to cover the image.
        pattern = tile
        while pattern.width < image.width or pattern.height < image.height:
            w, h = pattern.size
            expanded = Image.new("L", (min(w * 2, image.width), min(h * 2, image.height)))
            for offset in ((0, 0), (w, 0), (0, h), (w, h)):
                expanded.paste(pattern, offset)
            pattern = expanded
        rgb = ImageChops.add(rgb, pattern.crop((0, 0, *image.size)).convert("RGB"), offset=-128)
    rgb.putalpha(image.getchannel("A"))
    return rgb


def render(storage: LocalStorage, items: list[dict], styles: list[LayerStyle],
           *, preview: bool = False, solo: int | None = None) -> Image.Image:
    if len(items) != len(styles) or (solo is not None and not 0 <= solo < len(items)):
        raise ValueError("The layer selection does not match this image.")
    with Image.open(storage.path_for(items[0]["key"])) as base:
        width, height = base.size
        if base.getexif().get(274) in (5, 6, 7, 8):
            width, height = height, width
    scale = min(1, 900 / max(width, height)) if preview else 1
    size = (max(1, round(width * scale)), max(1, round(height * scale)))
    canvas = Image.new("RGBA", size)
    for index, (item, style) in enumerate(zip(items, styles)):
        if (solo is None and not style.visible) or (solo is not None and index != solo):
            continue
        layer = read_layer(storage, item["key"], size)
        canvas.alpha_composite(apply_style(layer, style, scale))
    return canvas
