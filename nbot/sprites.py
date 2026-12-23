from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

SPRITE_DIR = Path(__file__).resolve().parent / "assets" / "sprites"
SPRITE_HEIGHT = 230


def load_sprite(name: str, height: int = SPRITE_HEIGHT) -> Image.Image:
    image = Image.open(SPRITE_DIR / name).convert("RGBA")
    ratio = height / image.height
    size = (max(1, int(image.width * ratio)), height)
    image = image.resize(size, Image.Resampling.LANCZOS)
    image = remove_background(image)
    image = defringe(image)
    return crop_to_character(image)


def remove_background(image: Image.Image, tolerance: float = 42.0) -> Image.Image:
    arr = np.array(image)
    corners = np.stack(
        [arr[0, 0, :3], arr[0, -1, :3], arr[-1, 0, :3], arr[-1, -1, :3]]
    ).astype("float32")
    key = np.median(corners, axis=0)
    dist = np.linalg.norm(arr[:, :, :3].astype("float32") - key, axis=2)
    red = arr[:, :, 0].astype("int16")
    green = arr[:, :, 1].astype("int16")
    blue = arr[:, :, 2].astype("int16")
    magenta = (red > 145) & (blue > 95) & (green < 110) & (red > green + 45) & (blue > green + 15)
    # Only backdrop connected to the edge is removed. Similar interior colors stay solid.
    candidate = (dist < tolerance) | magenta
    background = _flood_from_edges(candidate)
    background |= dist < 28.0
    alpha = np.where(background, 0, 255).astype("uint8")
    alpha = _fill_interior_holes(alpha)
    arr[:, :, 3] = alpha
    return Image.fromarray(arr, "RGBA")


def _flood_from_edges(mask: np.ndarray) -> np.ndarray:
    height, width = mask.shape
    reached = np.zeros_like(mask, dtype=bool)
    stack: list[tuple[int, int]] = []
    for x in range(width):
        if mask[0, x]:
            stack.append((0, x))
        if mask[height - 1, x]:
            stack.append((height - 1, x))
    for y in range(height):
        if mask[y, 0]:
            stack.append((y, 0))
        if mask[y, width - 1]:
            stack.append((y, width - 1))
    while stack:
        y, x = stack.pop()
        if y < 0 or y >= height or x < 0 or x >= width or reached[y, x] or not mask[y, x]:
            continue
        reached[y, x] = True
        stack.extend(((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)))
    return reached


def _fill_interior_holes(alpha: np.ndarray) -> np.ndarray:
    transparent = alpha == 0
    exterior = _flood_from_edges(transparent)
    filled = alpha.copy()
    filled[transparent & ~exterior] = 255
    return filled


def defringe(image: Image.Image) -> Image.Image:
    arr = np.array(image)
    alpha = arr[:, :, 3]
    transparent = alpha == 0
    near_edge = transparent.copy()
    near_edge[1:, :] |= transparent[:-1, :]
    near_edge[:-1, :] |= transparent[1:, :]
    near_edge[:, 1:] |= transparent[:, :-1]
    near_edge[:, :-1] |= transparent[:, 1:]
    red = arr[:, :, 0].astype("int16")
    green = arr[:, :, 1].astype("int16")
    blue = arr[:, :, 2].astype("int16")
    pinkish = (red > green + 25) & (blue > green + 10) & (red > 120)
    arr[:, :, 3] = np.where(near_edge & pinkish, 0, alpha)
    return Image.fromarray(arr, "RGBA")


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


def fit_on_canvas(image: Image.Image, size: tuple[int, int]) -> Image.Image:
    canvas = Image.new("RGBA", size, (0, 0, 0, 0))
    x = (size[0] - image.width) // 2
    y = size[1] - image.height
    canvas.paste(image, (x, y), image)
    return canvas


def load_walk_cycle() -> list[Image.Image]:
    stride = load_sprite("walk_1.jpg")
    passing = load_sprite("walk_2.jpg")
    recover = load_sprite("walk_4.jpg")
    width = max(stride.width, passing.width, recover.width)
    height = max(stride.height, passing.height, recover.height)
    size = (width, height)
    return [
        fit_on_canvas(stride, size),
        fit_on_canvas(passing, size),
        fit_on_canvas(recover, size),
        fit_on_canvas(passing, size),
    ]
