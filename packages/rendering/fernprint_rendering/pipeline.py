from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

import cairosvg
from PIL import Image

from fernprint_templates.schema import PlateElement, TemplateDefinition
from fernprint_rendering.cut_guide import append_cut_guide
from fernprint_rendering.dogs import plate_path
from fernprint_rendering.fields import validate_field_values
from fernprint_rendering.layout import build_svg, resolve_layout_height_mm
from fernprint_rendering.media import MediaProfile, default_media_profile, mm_to_dots
from fernprint_rendering.mono import sha256


@dataclass(frozen=True)
class RenderResult:
    preview_png: bytes
    print_png: bytes
    svg: str
    width_dots: int
    height_dots: int
    checksum: str


def _png_to_mono(png_bytes: bytes, threshold: int = 128) -> bytes:
    img = Image.open(BytesIO(png_bytes)).convert("RGBA")
    gray = img.convert("L")
    mono = gray.point(lambda p: 0 if p < threshold else 255, mode="1")
    out = BytesIO()
    mono.save(out, format="PNG")
    return out.getvalue()


def render_label(
    template: TemplateDefinition,
    data: dict,
    *,
    profile: MediaProfile | None = None,
    style: str | None = None,
) -> RenderResult:
    del style  # style tokens reserved for M1+ theming
    profile = profile or default_media_profile()
    values = validate_field_values(template, data)
    height_mm = resolve_layout_height_mm(template, values)
    svg = build_svg(template, values, profile, height_mm)
    height_dots = mm_to_dots(height_mm, profile.dpi)
    png = cairosvg.svg2png(
        bytestring=svg.encode("utf-8"),
        output_width=profile.printable_width_dots,
        output_height=height_dots,
    )
    mono = _paste_plates(_png_to_mono(png), template, values, profile)
    mono = append_cut_guide(mono, dpi=profile.dpi)
    height_dots = Image.open(BytesIO(mono)).height
    checksum = sha256(mono)
    return RenderResult(
        preview_png=mono,
        print_png=mono,
        svg=svg,
        width_dots=profile.printable_width_dots,
        height_dots=height_dots,
        checksum=checksum,
    )


def _paste_plates(png_bytes: bytes, template: TemplateDefinition, values: dict, profile: MediaProfile) -> bytes:
    plates = [el for el in template.layout if isinstance(el, PlateElement)]
    if not plates:
        return png_bytes
    img = Image.open(BytesIO(png_bytes)).convert("1")
    for el in plates:
        label = el.name or str(values.get(el.field) or "")
        path = plate_path(el.pack, label)
        if not path.is_file():
            continue
        plate = Image.open(path).convert("1")
        x = mm_to_dots(el.box.x, profile.dpi)
        y = mm_to_dots(el.box.y, profile.dpi)
        w = mm_to_dots(el.box.width, profile.dpi)
        h = mm_to_dots(el.box.height, profile.dpi)
        if plate.size != (w, h):
            plate = plate.resize((max(1, w), max(1, h)), Image.Resampling.NEAREST)
        img.paste(plate, (x, y))
    out = BytesIO()
    img.save(out, format="PNG")
    return out.getvalue()


def write_artifacts(result: RenderResult, out_dir: Path, stem: str) -> dict[str, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    preview = out_dir / f"{stem}-preview.png"
    print_path = out_dir / f"{stem}-print.png"
    svg_path = out_dir / f"{stem}.svg"
    preview.write_bytes(result.preview_png)
    print_path.write_bytes(result.print_png)
    svg_path.write_text(result.svg, encoding="utf-8")
    return {"preview": preview, "print": print_path, "svg": svg_path}