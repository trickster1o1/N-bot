from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

SPRITE_DIR = Path(__file__).resolve().parent / "assets" / "sprites"
SPRITE_HEIGHT = 230


def load_sprite(name: str, height: int = SPRITE_HEIGHT) -> Image.Image:
    image = Image.open(SPRITE_DIR / name).convert("RGBA")
    image = remove_background(image)
    image = crop_to_character(image)
    ratio = height / image.height
    size = (max(1, int(image.width * ratio)), height)
    return image.resize(size, Image.Resampling.LANCZOS)


def remove_background(image: Image.Image, tolerance: float = 72.0) -> Image.Image:
    arr = np.array(image)
    corners = np.stack(
        [arr[0, 0, :3], arr[0, -1, :3], arr[-1, 0, :3], arr[-1, -1, :3]]
    ).astype("float32")
    key = np.median(corners, axis=0)
    dist = np.linalg.norm(arr[:, :, :3].astype("float32") - key, axis=2)
    alpha = np.clip((dist - tolerance) * 10.0, 0, 255).astype("uint8")
    red = arr[:, :, 0].astype("int16")
    green = arr[:, :, 1].astype("int16")
    blue = arr[:, :, 2].astype("int16")
    magenta = (red > 145) & (blue > 95) & (green < 110) & (red > green + 45) & (blue > green + 15)
    alpha = np.where(magenta, 0, alpha).astype("uint8")
    alpha = _erode_alpha(alpha)
    alpha = np.where(alpha >= 128, 255, 0).astype("uint8")
    arr[:, :, 3] = alpha
    return Image.fromarray(arr, "RGBA")


def _erode_alpha(alpha: np.ndarray) -> np.ndarray:
    padded = np.pad(alpha, 1, mode="edge")
    neighbors = [
        padded[1:-1, 1:-1],
        padded[:-2, 1:-1],
        padded[2:, 1:-1],
        padded[1:-1, :-2],
        padded[1:-1, 2:],
    ]
    return np.minimum.reduce(neighbors)


def crop_to_character(image: Image.Image, pad: int = 8) -> Image.Image:
    alpha = np.array(image.split()[-1])
    rows = np.where(alpha.max(axis=1) > 12)[0]
    cols = np.where(alpha.max(axis=0) > 12)[0]
    if rows.size == 0 or cols.size == 0:
        return image
    top = max(0, int(rows[0]) - pad)
    bottom = min(image.height, int(rows[-1]) + pad + 1)
    left = max(0, int(cols[0]) - pad)
    right = min(image.width, int(cols[-1]) + pad + 1)
    return image.crop((left, top, right, bottom))


def flipped(image: Image.Image) -> Image.Image:
    return ImageOps.mirror(image)


def opposite_stride(image: Image.Image) -> Image.Image:
    """Swap the stride by mirroring the legs and lower arms."""
    rgba = image.convert("RGBA")
    width, height = rgba.size
    hip = int(height * 0.62)
    upper = rgba.crop((0, 0, width, hip))
    legs = ImageOps.mirror(rgba.crop((0, hip, width, height)))
    out = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    out.paste(upper, (0, 0), upper)
    out.paste(legs, (0, hip), legs)
    return out


def fit_on_canvas(image: Image.Image, size: tuple[int, int]) -> Image.Image:
    canvas = Image.new("RGBA", size, (0, 0, 0, 0))
    x = (size[0] - image.width) // 2
    y = size[1] - image.height
    canvas.paste(image, (x, y), image)
    return canvas


def load_walk_cycle() -> list[Image.Image]:
    stride = load_sprite("walk_1.jpg")
    passing = load_sprite("walk_2.jpg")
    opposite = opposite_stride(stride)
    recover = load_sprite("walk_4.jpg")
    width = max(stride.width, passing.width, opposite.width, recover.width)
    height = max(stride.height, passing.height, opposite.height, recover.height)
    size = (width, height)
    return [
        fit_on_canvas(stride, size),
        fit_on_canvas(passing, size),
        fit_on_canvas(opposite, size),
        fit_on_canvas(recover, size),
    ]
