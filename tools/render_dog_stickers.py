"""Build named dog cutouts and the thermal sticker packs.

Run with the rembg venv, which has numpy, scipy, scikit-image, and Pillow:

    /tmp/dogcut/bin/python tools/render_dog_stickers.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage
from skimage.measure import find_contours

ROOT = Path("/tmp/dog-cutouts")
OUT = Path("/tmp/dog-styles")
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

W = 864


def load_cut(name: str) -> np.ndarray:
    return np.array(Image.open(ROOT / f"{name}.png").convert("RGBA"))


def crop_alpha(arr: np.ndarray, pad: int = 10) -> np.ndarray:
    ys, xs = np.where(arr[..., 3] > 20)
    if len(xs) == 0:
        return arr
    y0, y1 = max(0, ys.min() - pad), min(arr.shape[0], ys.max() + pad + 1)
    x0, x1 = max(0, xs.min() - pad), min(arr.shape[1], xs.max() + pad + 1)
    return arr[y0:y1, x0:x1]


def keep_largest(arr: np.ndarray, n: int = 1, min_size: int = 400) -> list[np.ndarray]:
    mask = arr[..., 3] > 30
    lab, count = ndimage.label(mask)
    if count == 0:
        return []
    sizes = ndimage.sum(mask, lab, range(1, count + 1))
    order = np.argsort(sizes)[::-1]
    out = []
    for idx in order[:n]:
        if sizes[idx] < min_size:
            continue
        part = arr.copy()
        part[..., 3] = np.where(lab == idx + 1, part[..., 3], 0)
        out.append(crop_alpha(part))
    return out


def drop_junk(arr: np.ndarray, dist_limit: float) -> np.ndarray:
    """Drop grass, leaves, and thin leashes. Thick collars stay."""
    arr = arr.copy()
    solid = arr[..., 3] > 40
    dist = ndimage.distance_transform_edt(solid)
    thin = dist < dist_limit
    r = arr[..., 0].astype(np.int16)
    g = arr[..., 1].astype(np.int16)
    b = arr[..., 2].astype(np.int16)
    green = (g > r + 16) & (g > b + 6) & (g > 55)
    leaf = (r > 105) & (r > b + 50) & (r > g + 12) & (g < 175) & (b < 130)
    blue = (b > r + 22) & (b > 60) & (b >= g - 10)
    arr[..., 3] = np.where(thin & (green | leaf | blue), 0, arr[..., 3])
    return arr


def cover_tag(arr: np.ndarray) -> np.ndarray:
    """Paint only the small yellow tag disk, so a phone number cannot print."""
    arr = arr.copy()
    r = arr[..., 0].astype(np.int16)
    g = arr[..., 1].astype(np.int16)
    b = arr[..., 2].astype(np.int16)
    a = arr[..., 3] > 80
    yellow = a & (r > 185) & (g > 150) & (b < 80) & ((r - b) > 90)
    lab, n = ndimage.label(yellow)
    if n == 0:
        return arr
    for i, size in enumerate(ndimage.sum(yellow, lab, range(1, n + 1)), start=1):
        if not 40 <= size <= 1200:
            continue
        blob = ndimage.binary_dilation(lab == i, iterations=1)
        med = np.median(arr[lab == i][:, :3], axis=0)
        arr[blob, 0] = med[0]
        arr[blob, 1] = med[1]
        arr[blob, 2] = med[2]
    return arr


def drop_dark_leash(arr: np.ndarray) -> np.ndarray:
    arr = arr.copy()
    solid = arr[..., 3] > 40
    dist = ndimage.distance_transform_edt(solid)
    h, w = solid.shape
    yy, xx = np.ogrid[:h, :w]
    gray = luma(arr)
    leash = solid & (gray < 55) & (dist <= 8) & (xx > int(w * 0.48)) & (yy > int(h * 0.46))
    leash = ndimage.binary_dilation(leash, iterations=1)
    arr[..., 3] = np.where(leash, 0, arr[..., 3])
    return arr


def cut_below_body(arr: np.ndarray) -> np.ndarray:
    """Drop a leash or strap that hangs below the wide part of the dog."""
    arr = arr.copy()
    widths = (arr[..., 3] > 40).sum(axis=1)
    if widths.max() < 20:
        return arr
    thresh = widths.max() * 0.18
    y = arr.shape[0] - 1
    while y > 0 and widths[y] < thresh:
        y -= 1
    if arr.shape[0] - 1 - y > 24:
        arr[y + 8 :, :, 3] = 0
    return arr


def drop_blue(arr: np.ndarray) -> np.ndarray:
    arr = arr.copy()
    r = arr[..., 0].astype(np.int16)
    g = arr[..., 1].astype(np.int16)
    b = arr[..., 2].astype(np.int16)
    blue = (arr[..., 3] > 20) & (b > 85) & (b > r + 16) & (b + 8 > g)
    arr[..., 3] = np.where(blue, 0, arr[..., 3])
    return arr


def drop_skin(arr: np.ndarray) -> np.ndarray:
    """Remove a hand at the corner. Tongues sit lower and stay."""
    arr = arr.copy()
    h, w = arr.shape[:2]
    r = arr[..., 0].astype(np.int16)
    g = arr[..., 1].astype(np.int16)
    b = arr[..., 2].astype(np.int16)
    yy = np.arange(h)[:, None]
    xx = np.arange(w)[None, :]
    skin = (
        (arr[..., 3] > 20)
        & (r > 140)
        & (r > g + 20)
        & (r > b + 16)
        & (yy < h * 0.24)
        & (xx < w * 0.42)
    )
    arr[..., 3] = np.where(skin, 0, arr[..., 3])
    return arr


def drop_leaves(arr: np.ndarray) -> np.ndarray:
    arr = arr.copy()
    r = arr[..., 0].astype(np.int16)
    g = arr[..., 1].astype(np.int16)
    b = arr[..., 2].astype(np.int16)
    leaf = (arr[..., 3] > 20) & (r > 100) & (r > g + 14) & (r > b + 32) & (b < 105) & (g < 165)
    arr[..., 3] = np.where(leaf, 0, arr[..., 3])
    return arr


def drop_edge_grass(arr: np.ndarray) -> np.ndarray:
    arr = arr.copy()
    r = arr[..., 0].astype(np.int16)
    g = arr[..., 1].astype(np.int16)
    b = arr[..., 2].astype(np.int16)
    solid = arr[..., 3] > 40
    dist = ndimage.distance_transform_edt(solid)
    green = (g > 50) & (g > r + 6) & (g + 8 > b)
    arr[..., 3] = np.where(green & (dist < 8), 0, arr[..., 3])
    return arr


def drop_grass(arr: np.ndarray) -> np.ndarray:
    arr = arr.copy()
    r = arr[..., 0].astype(np.int16)
    g = arr[..., 1].astype(np.int16)
    b = arr[..., 2].astype(np.int16)
    green = (arr[..., 3] > 20) & (g > 45) & (g > r + 4) & (g + 6 > b) & (g > b)
    arr[..., 3] = np.where(green, 0, arr[..., 3])
    return arr


def trim_narrow_top(arr: np.ndarray) -> np.ndarray:
    """Drop a hand that only occupies a narrow strip above the head."""
    arr = arr.copy()
    a = arr[..., 3] > 40
    widths = a.sum(axis=1)
    if widths.max() < 30:
        return arr
    wide = np.where(widths > widths.max() * 0.18)[0]
    if len(wide) == 0:
        return arr
    cut = int(wide[0])
    # keep a little fur above the wide part
    cut = max(0, cut - 4)
    arr[:cut, :, 3] = 0
    return arr


def prepare() -> dict[str, np.ndarray]:
    plates: dict[str, np.ndarray] = {}

    face = drop_dark_leash(cut_below_body(drop_junk(load_cut("humphrey-face"), 3.2)))
    face = cover_tag(face)
    plates["Humphrey"] = crop_alpha(face)

    deck = drop_junk(keep_largest(load_cut("humphrey-deck"), 1)[0], 3.0)
    plates["Humphrey deck"] = crop_alpha(deck)

    stand = drop_skin(trim_narrow_top(drop_junk(keep_largest(load_cut("pack-indoor"), 1)[0], 3.5)))
    stand[:40, :55, 3] = 0
    plates["Harry up"] = crop_alpha(stand)

    patio = keep_largest(load_cut("pair-patio"), 2)
    plates["Walter"] = crop_alpha(drop_junk(patio[0], 3.5))
    plates["Harry close"] = crop_alpha(drop_junk(patio[1], 3.5))
    pair = load_cut("pair-patio")
    lab, n = ndimage.label(pair[..., 3] > 30)
    sizes = ndimage.sum(pair[..., 3] > 30, lab, range(1, n + 1))
    keep_ids = set(np.argsort(sizes)[::-1][:2] + 1)
    pair[..., 3] = np.where(np.isin(lab, list(keep_ids)), pair[..., 3], 0)
    plates["Walter and Harry"] = crop_alpha(pair)

    night = keep_largest(load_cut("pair-night"), 2)
    # keep_largest returns largest first. Night right (Chewy) is the larger one.
    plates["Chewy night"] = crop_alpha(night[0])
    pair_n = load_cut("pair-night")
    lab, n = ndimage.label(pair_n[..., 3] > 30)
    sizes = ndimage.sum(pair_n[..., 3] > 30, lab, range(1, n + 1))
    keep_ids = set(np.argsort(sizes)[::-1][:2] + 1)
    pair_n[..., 3] = np.where(np.isin(lab, list(keep_ids)), pair_n[..., 3], 0)
    plates["Harry and Chewy"] = crop_alpha(pair_n)

    squint = load_cut("wheaten-squint")[:, 460:]
    squint = drop_dark_leash(squint)
    squint = squint[: int(squint.shape[0] * 0.72), :]
    plates["Harry sun"] = crop_alpha(squint)

    park = drop_edge_grass(drop_dark_leash(drop_junk(load_cut("wheaten-park"), 4.0)))
    plates["Chewy"] = crop_alpha(park)

    paws = drop_dark_leash(cut_below_body(drop_junk(keep_largest(load_cut("humphrey-paws"), 1)[0], 3.2)))
    plates["Harry paws"] = crop_alpha(paws)
    return plates


def luma(arr: np.ndarray) -> np.ndarray:
    rgb = arr[..., :3].astype(np.float32)
    return rgb[..., 0] * 0.2126 + rgb[..., 1] * 0.7152 + rgb[..., 2] * 0.0722


def smooth_mask(arr: np.ndarray, sigma: float = 1.2) -> np.ndarray:
    a = arr[..., 3].astype(np.float32) / 255.0
    a = ndimage.gaussian_filter(a, sigma)
    return a > 0.45


def fit(arr: np.ndarray, bw: int, bh: int, max_scale: float = 2.4) -> tuple[Image.Image, tuple[int, int]]:
    im = Image.fromarray(arr, "RGBA")
    scale = min(bw / im.width, bh / im.height, max_scale)
    nw, nh = max(1, int(im.width * scale)), max(1, int(im.height * scale))
    im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    x = (bw - nw) // 2
    y = (bh - nh) // 2
    return im, (x, y)


def font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT if bold else FONT_REG, size)


def text_width(draw: ImageDraw.ImageDraw, text: str, face: ImageFont.FreeTypeFont) -> int:
    return int(draw.textlength(text, font=face))


def floyd(gray: Image.Image) -> Image.Image:
    return gray.convert("1", dither=Image.Dither.FLOYDSTEINBERG)


def paste_gray(canvas_l: np.ndarray, dog: Image.Image, origin: tuple[int, int], curve) -> np.ndarray:
    arr = np.array(dog)
    gray = luma(arr)
    alpha = arr[..., 3].astype(np.float32) / 255.0
    gray = curve(gray)
    x, y = origin
    h, w = gray.shape
    view = canvas_l[y : y + h, x : x + w]
    a = alpha
    view[:] = view * (1 - a) + gray * a
    return canvas_l


def engraving(plate: np.ndarray, label: str, height: int = 1040) -> Image.Image:
    canvas = np.full((height, W), 255, np.float32)
    dog, origin = fit(plate, W - 70, height - 150, 2.6)
    arr = np.array(dog)

    def curve(g):
        t = g / 255.0
        t = np.where(t > 0.72, 0.72 + (t - 0.72) * 0.42, t)
        t = np.clip(t * 1.05, 0, 1)
        return t * 255.0

    paste_gray(canvas, dog, origin, curve)
    mask = smooth_mask(arr, 0.8)
    edge = ndimage.binary_dilation(mask, iterations=2) & ~mask
    x, y = origin
    canvas[y : y + edge.shape[0], x : x + edge.shape[1]][edge] = 0
    img = floyd(Image.fromarray(canvas.astype(np.uint8), "L"))
    draw = ImageDraw.Draw(img)
    face = font(46)
    tw = text_width(draw, label, face)
    draw.text(((W - tw) / 2, height - 108), label, font=face, fill=0)
    return img


def charcoal(plate: np.ndarray, label: str, height: int = 1040) -> Image.Image:
    canvas = np.full((height, W), 255, np.float32)
    dog, origin = fit(plate, W - 90, height - 160, 2.5)
    arr = np.array(dog)
    gray = luma(arr)
    soft = ndimage.gaussian_filter(gray, 1.6)
    detail = gray - soft
    tone = soft + detail * 1.35
    # Smudge the edge by using a blurred alpha.
    alpha = ndimage.gaussian_filter(arr[..., 3].astype(np.float32) / 255.0, 1.3)
    alpha = np.clip(alpha * 1.15, 0, 1)
    tone = np.clip(tone, 0, 255)
    # Paper grain.
    rng = np.random.default_rng(sum(ord(ch) for ch in label) + 17)
    grain = rng.normal(0, 6, tone.shape)
    tone = np.clip(tone + grain * np.clip(alpha, 0, 1), 0, 255)
    # Keep eyes and nose crisp.
    crisp = gray < 78
    tone = np.where(crisp, gray * 0.85, tone)
    x, y = origin
    h, w = tone.shape
    view = canvas[y : y + h, x : x + w]
    view[:] = view * (1 - alpha) + tone * alpha
    img = floyd(Image.fromarray(canvas.astype(np.uint8), "L"))
    draw = ImageDraw.Draw(img)
    face = font(34, bold=False)
    tw = text_width(draw, label.upper(), face)
    draw.text(((W - tw) / 2, height - 96), label.upper(), font=face, fill=0)
    return img


def _resample(points: np.ndarray, count: int) -> np.ndarray:
    if len(points) < 2:
        return points
    delta = np.hypot(np.diff(points[:, 0]), np.diff(points[:, 1]))
    travel = np.concatenate([[0], np.cumsum(delta)])
    if travel[-1] < 1:
        return points[:2]
    targets = np.linspace(0, travel[-1], count)
    return np.stack(
        [np.interp(targets, travel, points[:, 0]), np.interp(targets, travel, points[:, 1])],
        axis=1,
    )


def _rdp(points: np.ndarray, epsilon: float) -> np.ndarray:
    if len(points) < 3:
        return points
    start, end = points[0], points[-1]
    seg = end - start
    norm = np.linalg.norm(seg) or 1.0
    dist = np.abs(seg[0] * (start[1] - points[:, 1]) - seg[1] * (start[0] - points[:, 0])) / norm
    idx = int(np.argmax(dist))
    if dist[idx] > epsilon:
        left = _rdp(points[: idx + 1], epsilon)
        right = _rdp(points[idx:], epsilon)
        return np.vstack([left[:-1], right])
    return np.vstack([start, end])


def _loop(center: np.ndarray, radius: float) -> np.ndarray:
    ang = np.linspace(0, 2 * np.pi, 18, endpoint=True)
    return np.stack([center[0] + radius * np.cos(ang), center[1] + radius * np.sin(ang)], axis=1)


def one_line(plate: np.ndarray, label: str, height: int = 980) -> Image.Image:
    dog, origin = fit(plate, W - 120, height - 170, 2.8)
    arr = np.array(dog)
    mask = ndimage.gaussian_filter(arr[..., 3].astype(np.float32) / 255.0, 3.2) > 0.5
    mask = ndimage.binary_fill_holes(mask)
    contours = find_contours(mask.astype(float), 0.5)
    img = Image.new("L", (W, height), 255)
    if not contours:
        return img.convert("1", dither=Image.Dither.NONE)
    contour = max(contours, key=len)
    # find_contours returns (row, col)
    pts = np.stack([contour[:, 1], contour[:, 0]], axis=1)
    pts = _resample(pts, 160)
    gray = luma(arr)
    dark = (gray < 60) & mask
    lab, n = ndimage.label(dark)
    blobs = []
    if n:
        for i, size in enumerate(ndimage.sum(dark, lab, range(1, n + 1)), start=1):
            if 12 <= size <= 900:
                cy, cx = ndimage.center_of_mass(dark, lab, i)
                blobs.append((size, np.array([cx, cy])))
    blobs.sort(key=lambda b: b[1][1])  # top first
    targets: list[tuple[np.ndarray, float]] = [(b[1], 7) for b in blobs[:2]]
    if len(blobs) > 2:
        nose = max(blobs[2:], key=lambda b: b[0])
        targets.append((nose[1], 11))
    for center, radius in targets:
        if len(pts) < 4:
            break
        d = np.hypot(pts[:, 0] - center[0], pts[:, 1] - center[1])
        i = int(np.argmin(d))
        if d[i] > 28:
            continue
        loop = _loop(center, radius)
        pts = np.vstack([pts[: i + 1], loop, pts[i:]])
    pts[:, 0] += origin[0]
    pts[:, 1] += origin[1]
    step = max(1, len(pts) // 180)
    draw = ImageDraw.Draw(img)
    seq = [(float(p[0]), float(p[1])) for p in pts[::step]]
    if seq[0] != seq[-1]:
        seq.append(seq[0])
    if len(seq) > 1:
        draw.line(seq, fill=0, width=7)
    face = font(34, bold=False)
    tw = text_width(draw, label, face)
    draw.text(((W - tw) / 2, height - 90), label, font=face, fill=0)
    return img.convert("1", dither=Image.Dither.NONE)


def linocut(plate: np.ndarray, label: str, height: int = 1040) -> Image.Image:
    dog, origin = fit(plate, W - 100, height - 200, 2.6)
    arr = np.array(dog)
    gray = luma(arr)
    mask = smooth_mask(arr, 1.1)
    mask = ndimage.binary_fill_holes(mask)
    # Bite the edge so the cut looks hand-carved.
    rng = np.random.default_rng(7 + len(label) * 13)
    edge = mask & ~ndimage.binary_erosion(mask, iterations=2)
    bite = edge & (rng.random(mask.shape) > 0.55)
    block = mask & ~bite
    # Gouge pale fur, keep eyes, nose, and mouth.
    pale = gray > 150
    yy, xx = np.mgrid[0 : mask.shape[0], 0 : mask.shape[1]]
    gouge = ((yy + xx * 0.35 + rng.integers(0, 5, mask.shape)) % 9) < 2
    carved = block & ~(pale & gouge & (gray > 90))
    carved = carved | ((gray < 70) & mask)
    canvas = np.ones((height, W), np.uint8) * 255
    x, y = origin
    canvas[y : y + carved.shape[0], x : x + carved.shape[1]][carved] = 0
    img = Image.fromarray(canvas, "L").convert("1", dither=Image.Dither.NONE)
    draw = ImageDraw.Draw(img)
    bar_top = height - 118
    draw.rectangle((48, bar_top, W - 48, height - 46), fill=0)
    face = font(42)
    tw = text_width(draw, label.upper(), face)
    draw.text(((W - tw) / 2, bar_top + 22), label.upper(), font=face, fill=1)
    return img


def etching(plate: np.ndarray, label: str, height: int = 1080) -> Image.Image:
    dog, origin = fit(plate, W - 150, height - 220, 2.5)
    arr = np.array(dog)
    gray = luma(arr)
    mask = smooth_mask(arr, 0.9)
    dark = np.clip(255 - gray, 0, 255)
    h, w = gray.shape
    yy, xx = np.mgrid[0:h, 0:w]
    ink = np.zeros((h, w), bool)
    ink |= mask & (((xx + yy) % 6) == 0) & (dark > 45)
    ink |= mask & (((xx - yy) % 6) == 0) & (dark > 110)
    ink |= mask & (((xx + 2 * yy) % 7) == 0) & (dark > 170)
    stipple = mask & (((xx * 3 + yy * 5) % 11) == 0) & (dark > 28) & (dark < 150)
    ink |= stipple
    ink |= (gray < 48) & mask
    edge = ndimage.binary_dilation(mask, iterations=1) & ~ndimage.binary_erosion(mask, iterations=1)
    ink |= edge
    canvas = np.ones((height, W), np.uint8) * 255
    x, y = origin
    canvas[y : y + h, x : x + w][ink] = 0
    img = Image.fromarray(canvas, "L").convert("1", dither=Image.Dither.NONE)
    draw = ImageDraw.Draw(img)
    m = 36
    draw.rectangle((m, m, W - m, height - m), outline=0, width=2)
    draw.rectangle((m + 8, m + 8, W - m - 8, height - m - 8), outline=0, width=1)
    face = font(32, bold=False)
    caption = label.upper()
    tw = text_width(draw, caption, face)
    draw.text(((W - tw) / 2, height - 92), caption, font=face, fill=0)
    draw.line((W / 2 - tw / 2, height - 100, W / 2 + tw / 2, height - 100), fill=0, width=1)
    return img


def stencil(plate: np.ndarray, label: str, height: int = 1000) -> Image.Image:
    dog, origin = fit(plate, W - 80, height - 180, 2.8)
    arr = np.array(dog)
    gray = luma(arr)
    mask = ndimage.binary_fill_holes(arr[..., 3] > 100)
    mask = ndimage.gaussian_filter(mask.astype(np.float32), 2.0) > 0.55
    mask = ndimage.binary_fill_holes(mask)
    dark = (gray < 48) & mask
    lab, n = ndimage.label(dark)
    eyes = mask.copy()
    candidates = []
    if n:
        for i, size in enumerate(ndimage.sum(dark, lab, range(1, n + 1)), start=1):
            if 20 <= size <= 180:
                cy, cx = ndimage.center_of_mass(dark, lab, i)
                if cy < mask.shape[0] * 0.5:
                    candidates.append((cy, i))
        candidates.sort()
        for _cy, i in candidates[:2]:
            eyes[lab == i] = False
    canvas = np.ones((height, W), np.uint8) * 255
    x, y = origin
    canvas[y : y + eyes.shape[0], x : x + eyes.shape[1]][eyes] = 0
    img = Image.fromarray(canvas, "L").convert("1", dither=Image.Dither.NONE)
    draw = ImageDraw.Draw(img)
    face = font(54)
    tw = text_width(draw, label.upper(), face)
    tx = (W - tw) / 2
    ty = height - 130
    draw.text((tx, ty), label.upper(), font=face, fill=0)
    # Stencil bridges.
    draw.line((tx - 4, ty + 22, tx + tw + 4, ty + 22), fill=1, width=3)
    draw.line((tx - 4, ty + 40, tx + tw + 4, ty + 40), fill=1, width=3)
    return img


def sumi(plate: np.ndarray, label: str, height: int = 1100) -> Image.Image:
    dog, origin = fit(plate, int(W * 0.62), height - 220, 2.4)
    # Sit the painting left, leave quiet paper on the right.
    origin = (70, origin[1] + 30)
    arr = np.array(dog)
    gray = luma(arr)
    alpha = ndimage.gaussian_filter(arr[..., 3].astype(np.float32) / 255.0, 2.4)
    wash = ndimage.gaussian_filter(gray, 2.8)
    # Dilute the body. Pool ink on the dark features.
    ink = 210 + (wash - 128) * 0.28
    dark = gray < 90
    ink = np.where(dark, gray * 0.55 + 20, ink)
    ink = np.clip(ink, 0, 255)
    canvas = np.full((height, W), 255, np.float32)
    x, y = origin
    h, w = ink.shape
    if y + h > height - 40:
        y = max(20, height - 40 - h)
        origin = (x, y)
    view = canvas[y : y + h, x : x + w]
    a = np.clip(alpha * 0.85, 0, 1)
    view[:] = view * (1 - a) + ink * a
    img = floyd(Image.fromarray(canvas.astype(np.uint8), "L"))
    draw = ImageDraw.Draw(img)
    # Dry-brush contour, broken on purpose.
    mask = smooth_mask(arr, 1.6)
    edge = ndimage.binary_dilation(mask, iterations=2) & ~ndimage.binary_erosion(mask, iterations=1)
    ys, xs = np.where(edge)
    rng = np.random.default_rng(len(label) * 99 + 3)
    if len(xs):
        step = max(1, len(xs) // 700)
        for px, py in zip(xs[::step], ys[::step]):
            if rng.random() < 0.35:
                continue
            jx, jy = int(rng.integers(-2, 3)), int(rng.integers(-2, 3))
            draw.ellipse(
                (x + px + jx, y + py + jy, x + px + jx + 2, y + py + jy + 2),
                fill=0,
            )
    face = font(28)
    if "&" in label:
        tw = text_width(draw, label, face)
        draw.text((W - tw - 48, height - 90), label, font=face, fill=0)
    else:
        vx = W - 120
        for i, ch in enumerate(label.upper()):
            draw.text((vx, 80 + i * 40), ch, font=face, fill=0)
    return img


PRINT_NAME = {
    "Humphrey": "Humphrey",
    "Humphrey deck": "Humphrey",
    "Harry up": "Harry",
    "Walter": "Walter",
    "Harry close": "Harry",
    "Walter and Harry": "Walter & Harry",
    "Chewy night": "Chewy",
    "Harry and Chewy": "Harry & Chewy",
    "Harry sun": "Harry",
    "Chewy": "Chewy",
    "Harry paws": "Harry",
    "Harry leaves": "Harry",
}


PACKS = {
    "engraving": engraving,
    "charcoal": charcoal,
    "line": one_line,
    "linocut": linocut,
    "etching": etching,
    "stencil": stencil,
    "sumi": sumi,
}


def main() -> None:
    samples_only = "--samples" in sys.argv
    plates = prepare()
    named = OUT / "named"
    named.mkdir(parents=True, exist_ok=True)
    for label, arr in plates.items():
        im = Image.fromarray(arr, "RGBA")
        bg = Image.new("RGB", im.size, (180, 180, 180))
        bg.paste(im, mask=im.split()[-1])
        bg.thumbnail((520, 520))
        bg.save(named / f"{label.replace(' ', '-')}.jpg", quality=85)
        print("cut", label, arr.shape[1], arr.shape[0], flush=True)
    want = {"Humphrey", "Harry paws", "Chewy", "Walter and Harry"} if samples_only else set(plates)
    for pack, fn in PACKS.items():
        dest = OUT / pack
        dest.mkdir(parents=True, exist_ok=True)
        for label, arr in plates.items():
            if label not in want:
                continue
            img = fn(arr, PRINT_NAME[label])
            # sumi uses the first word as the vertical name; pass the short name
            path = dest / f"{label.replace(' ', '-')}.png"
            img.save(path)
            print(pack, label, img.size, flush=True)


if __name__ == "__main__":
    main()
