"""Four-dog sticker sheets: photo, engraving, cartoon, newspaper, charcoal.

Run with the rembg venv (numpy, scipy, scikit-image, Pillow):

    /tmp/dogcut/bin/python tools/render_dog_sheets.py
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from skimage.measure import find_contours

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "dogstickers", ROOT / "tools" / "render_dog_stickers.py"
)
stickers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stickers)

OUT = ROOT / "packages" / "rendering" / "fernprint_rendering" / "assets" / "dogs"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

W = 864
MARGIN = 18
GUTTER = 20
CAP = 44
IMG_H = 418
CELL_W = (W - 2 * MARGIN - GUTTER) // 2
ROW_H = IMG_H + CAP
SHEET_H = 2 * MARGIN + GUTTER + 2 * ROW_H

# Humphrey's joke is the sock thing. The others stay short and silly.
CELLS = [
    ("Humphrey", "Humphrey", "Wow!", "Sock!"),
    ("Harry sun", "Harry", "Great job", "I pooped"),
    ("Walter", "Walter", "Nice!", "Not me"),
    ("Chewy", "Chewy", "Good dog", "Treat?"),
]
CAPTIONS = {
    "None": 0,
    "Dog name": 1,
    "Encouragement": 2,
    "Joke": 3,
}


def frame(arr: np.ndarray) -> np.ndarray:
    """Keep the whole head. Only the little yellow tag disk is painted over."""
    arr = stickers.cover_tag(arr)
    solid = arr[..., 3] > 30
    lab, n = ndimage.label(solid)
    if n:
        sizes = ndimage.sum(solid, lab, range(1, n + 1))
        keep = int(np.argmax(sizes)) + 1
        arr = arr.copy()
        arr[..., 3] = np.where(lab == keep, arr[..., 3], 0)
    return stickers.crop_alpha(arr, pad=18)


def mask_of(arr: np.ndarray, sigma: float) -> np.ndarray:
    soft = ndimage.gaussian_filter(arr[..., 3].astype(np.float32) / 255.0, sigma)
    mask = soft > 0.5
    mask = ndimage.binary_fill_holes(mask)
    return mask


def components(mask: np.ndarray, min_size: int, max_size: int) -> list[dict]:
    lab, n = ndimage.label(mask)
    found = []
    if n == 0:
        return found
    for i, size in enumerate(ndimage.sum(mask, lab, range(1, n + 1)), start=1):
        size = int(size)
        if not min_size <= size <= max_size:
            continue
        ys, xs = np.where(lab == i)
        found.append(
            {
                "size": size,
                "ys": ys,
                "xs": xs,
                "cx": float(xs.mean()),
                "cy": float(ys.mean()),
                "x0": int(xs.min()),
                "x1": int(xs.max()),
                "y0": int(ys.min()),
                "y1": int(ys.max()),
            }
        )
    return found


def smooth_closed(pts: np.ndarray, passes: int = 4) -> np.ndarray:
    for _ in range(passes):
        pts = 0.25 * np.roll(pts, 1, axis=0) + 0.5 * pts + 0.25 * np.roll(pts, -1, axis=0)
    return pts


def draw_outline(draw: ImageDraw.ImageDraw, mask: np.ndarray, origin: tuple[int, int], width: int) -> None:
    contours = find_contours(mask.astype(float), 0.5)
    if not contours:
        return
    contour = max(contours, key=len)
    pts = np.stack([contour[:, 1], contour[:, 0]], axis=1)
    pts = stickers._resample(pts, 140)
    pts = smooth_closed(pts, 4)
    pts[:, 0] += origin[0]
    pts[:, 1] += origin[1]
    seq = [(float(p[0]), float(p[1])) for p in pts]
    seq.append(seq[0])
    draw.line(seq, fill=0, width=width, joint="curve")


def lift_tone(gray: np.ndarray) -> np.ndarray:
    """Open up a shaded face. White fur stays paper-white; eyes and nose stay dark."""
    g = gray.astype(np.float32)
    local = ndimage.gaussian_filter(g, 16)
    detail = g - local
    base = local * 0.45 + 100
    t = np.clip(base + detail * 1.35, 0, 255)
    t = np.where(g > 176, np.maximum(t, g), t)
    t = np.where(g < 32, g * 0.65, t)
    return np.clip(t, 0, 255)


def photo_cell(arr: np.ndarray, origin: tuple[int, int], bw: int, bh: int) -> Image.Image:
    canvas = np.full((bh, bw), 255, np.float32)
    gray = stickers.luma(arr)
    alpha = arr[..., 3].astype(np.float32) / 255.0
    tone = lift_tone(gray)
    x, y = origin
    h, w = tone.shape
    view = canvas[y : y + h, x : x + w]
    view[:] = view * (1 - alpha) + tone * alpha
    mask = mask_of(arr, 0.7)
    edge = ndimage.binary_dilation(mask, iterations=1) & ~mask
    canvas[y : y + h, x : x + w][edge] = 0
    return stickers.floyd(Image.fromarray(canvas.astype(np.uint8), "L"))


def _paste_tone(canvas: np.ndarray, tone: np.ndarray, alpha: np.ndarray, origin: tuple[int, int]) -> None:
    x, y = origin
    h, w = tone.shape
    view = canvas[y : y + h, x : x + w]
    a = alpha.astype(np.float32)
    view[:] = view * (1 - a) + tone * a


def engraving_cell(arr: np.ndarray, origin: tuple[int, int], bw: int, bh: int) -> Image.Image:
    """The first engraving: Floyd dither, white fur kept, a hard keyline."""
    canvas = np.full((bh, bw), 255, np.float32)
    gray = stickers.luma(arr)
    alpha = arr[..., 3].astype(np.float32) / 255.0
    t = gray / 255.0
    t = np.where(t > 0.72, 0.72 + (t - 0.72) * 0.42, t)
    tone = np.clip(t * 1.05, 0, 1) * 255.0
    _paste_tone(canvas, tone, alpha, origin)
    mask = mask_of(arr, 0.8)
    edge = ndimage.binary_dilation(mask, iterations=2) & ~mask
    x, y = origin
    canvas[y : y + edge.shape[0], x : x + edge.shape[1]][edge] = 0
    return stickers.floyd(Image.fromarray(canvas.astype(np.uint8), "L"))


def charcoal_cell(arr: np.ndarray, origin: tuple[int, int], bw: int, bh: int) -> Image.Image:
    """Soft pencil. Grain stays inside the dog, and the eyes stay sharp."""
    canvas = np.full((bh, bw), 255, np.float32)
    gray = stickers.luma(arr)
    soft = ndimage.gaussian_filter(gray, 1.7)
    tone = np.clip(soft + (gray - soft) * 0.55, 0, 255)
    alpha = ndimage.gaussian_filter(arr[..., 3].astype(np.float32) / 255.0, 0.8)
    alpha = np.clip(alpha, 0, 1)
    rng = np.random.default_rng(11)
    tone = np.clip(tone + rng.normal(0, 7, tone.shape) * alpha, 0, 255)
    tone = np.where(gray < 72, gray * 0.82, tone)
    _paste_tone(canvas, tone, alpha, origin)
    return stickers.floyd(Image.fromarray(canvas.astype(np.uint8), "L"))


def newspaper_cell(arr: np.ndarray, origin: tuple[int, int], bw: int, bh: int) -> Image.Image:
    """Round newsprint dots. Dot size is the grey, the way a paper screen works."""
    gray = stickers.luma(arr)
    alpha = arr[..., 3].astype(np.float32) / 255.0
    mask = mask_of(arr, 0.6)
    # A light curve so white coats stay open and the nose still fills in.
    t = np.clip(gray / 255.0, 0, 1)
    t = np.where(t > 0.78, 0.78 + (t - 0.78) * 1.3, t)
    darkness = np.clip(1.0 - t, 0, 1)
    pitch = 6
    h, w = gray.shape
    yy = (np.arange(h) % pitch) - (pitch - 1) / 2.0
    xx = (np.arange(w) % pitch) - (pitch - 1) / 2.0
    dist = np.sqrt(yy[:, None] ** 2 + xx[None, :] ** 2) / (pitch * 0.52)
    ink = mask & (darkness > 0.10) & (dist < np.clip((darkness - 0.06) / 0.94, 0, 1.15))
    canvas = np.full((bh, bw), 255, np.uint8)
    x, y = origin
    canvas[y : y + h, x : x + w][ink] = 0
    # A thin keyline so a white coat still has an edge on the paper.
    edge = ndimage.binary_dilation(mask, iterations=1) & ~mask
    canvas[y : y + h, x : x + w][edge] = 0
    return Image.fromarray(canvas, "L").convert("1", dither=Image.Dither.NONE)


def cartoon_cell(arr: np.ndarray, origin: tuple[int, int], bw: int, bh: int) -> Image.Image:
    """Dramatic ink cartoon: white fur, solid features, hatched shadow, heavy contour."""
    gray = stickers.luma(arr)
    mask = mask_of(arr, 1.1)
    h, w = gray.shape
    # Only the real dark features go solid: eyes, nose, mouth, collar.
    feature = mask & (gray < 42)
    feature = ndimage.binary_opening(feature, iterations=1)
    feature = ndimage.binary_closing(feature, iterations=2)
    feature = ndimage.binary_fill_holes(feature)
    feature = ndimage.gaussian_filter(feature.astype(np.float32), 0.6) > 0.5
    feature = ndimage.binary_dilation(feature, iterations=1)
    yy, xx = np.mgrid[0:h, 0:w]
    # The shadow side is bold hatch, so a dark face stays a face.
    shade = mask & (gray < 92) & ~ndimage.binary_dilation(feature, iterations=2)
    shade = ndimage.binary_opening(shade, iterations=1)
    hatch = shade & (((xx + yy) % 5) < 2)
    deep = mask & (gray < 62) & ~feature
    cross = deep & (((xx - yy) % 5) < 2)
    ink = feature | hatch | cross
    r = arr[..., 0].astype(np.int16)
    gch = arr[..., 1].astype(np.int16)
    b = arr[..., 2].astype(np.int16)
    pink = mask & (r > 175) & (gch > 105) & (b > 105) & (r > gch + 18) & (np.abs(gch - b) < 45)
    pink = ndimage.binary_closing(ndimage.binary_opening(pink, iterations=1), iterations=2)
    tongues = [blob for blob in components(pink, 80, int(mask.sum() * 0.18) or 80) if blob["cy"] > h * 0.28]
    if tongues:
        tongue = max(tongues, key=lambda blob: blob["size"])
        tmask = np.zeros((h, w), bool)
        tmask[tongue["ys"], tongue["xs"]] = True
        tmask = ndimage.gaussian_filter(ndimage.binary_fill_holes(tmask).astype(np.float32), 1.3) > 0.5
        ink &= ~ndimage.binary_dilation(tmask, iterations=1)
        edge = tmask & ~ndimage.binary_erosion(tmask, iterations=2)
        ink |= edge | (tmask & (((xx + 2 * yy) % 5) == 0))
    ink &= ndimage.binary_dilation(mask, iterations=1)
    canvas = np.full((bh, bw), 255, np.uint8)
    x, y = origin
    canvas[y : y + h, x : x + w][ink] = 0
    img = Image.fromarray(canvas, "L")
    draw = ImageDraw.Draw(img)
    draw_outline(draw, mask_of(arr, 2.3), origin, 9)
    return img.convert("1", dither=Image.Dither.NONE)


STYLES = {
    "photo": photo_cell,
    "engraving": engraving_cell,
    "cartoon": cartoon_cell,
    "newspaper": newspaper_cell,
    "charcoal": charcoal_cell,
}


def render_cells(plates: dict[str, np.ndarray]) -> dict[str, list[Image.Image]]:
    made: dict[str, list[Image.Image]] = {}
    for name, fn in STYLES.items():
        cells = []
        for key, *_rest in CELLS:
            src = plates[key]
            if key == "Harry sun":
                # The full frame shrinks his face and slices the crown against the cell.
                # Keep the head through the chin, including the topknot.
                src = src[: int(src.shape[0] * 0.70)]
            plate = frame(src)
            dog, origin = stickers.fit(plate, CELL_W - 28, IMG_H - 24, 3.0)
            cell = fn(np.array(dog), origin, CELL_W, IMG_H)
            cells.append(cell)
        made[name] = cells
    return made


def caption_size(text: str, max_w: int):
    from PIL import ImageFont

    size = 34
    face = ImageFont.truetype(FONT, size)
    while size > 16 and face.getlength(text) > max_w:
        size -= 2
        face = ImageFont.truetype(FONT, size)
    return face


def dotted(draw: ImageDraw.ImageDraw, x0: int, y0: int, x1: int, y1: int) -> None:
    if x0 == x1:
        y = y0
        while y < y1:
            draw.line([(x0, y), (x0, min(y1, y + 4))], fill=0, width=1)
            y += 10
        return
    x = x0
    while x < x1:
        draw.line([(x, y0), (min(x1, x + 4), y0)], fill=0, width=1)
        x += 10


def stamp_text(sheet: Image.Image, text: str, x: int, y: int, max_w: int) -> None:
    """TrueType draws gray edges. Threshold them so the printer gets a solid word."""
    face = caption_size(text, max_w)
    layer = Image.new("L", sheet.size, 255)
    draw = ImageDraw.Draw(layer)
    tw = int(draw.textlength(text, font=face))
    draw.text((x + (max_w - tw) / 2, y), text, font=face, fill=0)
    ink = np.array(layer) < 160
    base = np.array(sheet)
    base[ink] = 0
    sheet.paste(Image.fromarray(base, "L"))


def compose(cells: list[Image.Image], mode: str) -> Image.Image:
    sheet = Image.new("L", (W, SHEET_H), 255)
    draw = ImageDraw.Draw(sheet)
    words = {
        "None": ["", "", "", ""],
        "Dog name": [row[1] for row in CELLS],
        "Encouragement": [row[2] for row in CELLS],
        "Joke": [row[3] for row in CELLS],
    }[mode]
    xs = [MARGIN, MARGIN + CELL_W + GUTTER]
    ys = [MARGIN, MARGIN + ROW_H + GUTTER]
    for i, cell in enumerate(cells):
        col, row = i % 2, i // 2
        x, y = xs[col], ys[row]
        sheet.paste(cell.convert("L"), (x, y))
        if words[i]:
            stamp_text(sheet, words[i], x, y + IMG_H + 6, CELL_W)
    vx = MARGIN + CELL_W + GUTTER // 2
    for row_y in ys:
        dotted(draw, vx, row_y + 6, vx, row_y + IMG_H - 4)
    hy = MARGIN + ROW_H + GUTTER // 2
    dotted(draw, MARGIN, hy, W - MARGIN, hy)
    return sheet.convert("1", dither=Image.Dither.NONE)


def main() -> None:
    plates = stickers.prepare()
    cells = render_cells(plates)
    mm = SHEET_H * 25.4 / 300
    print(f"sheet {W}x{SHEET_H}  height_mm={mm:.6f}")
    for pack, group in cells.items():
        dest = OUT / pack
        dest.mkdir(parents=True, exist_ok=True)
        for mode in CAPTIONS:
            img = compose(group, mode)
            path = dest / f"{mode.replace(' ', '-')}.png"
            img.save(path)
            print(pack, mode, path.name, img.size)


if __name__ == "__main__":
    main()
