import pytest
from PIL import Image

from fernprint_rendering.mono import sha256
from fernprint_rendering.pipeline import render_label

try:
    import zxingcpp  # type: ignore

    HAS_ZXING = True
except ImportError:
    HAS_ZXING = False


def _golden_sha(template_id: str, golden_dir) -> str:
    path = golden_dir / f"{template_id.replace('.', '_')}.sha256"
    return path.read_text(encoding="utf-8").strip()


def _ensure_golden(template, golden_dir):
    safe = template.id.replace(".", "_")
    sha_path = golden_dir / f"{safe}.sha256"
    result = render_label(template, template.sample_data)
    digest = sha256(result.print_png)
    if not sha_path.is_file():
        sha_path.write_text(digest + "\n", encoding="utf-8")
        (golden_dir / f"{safe}.png").write_bytes(result.print_png)
    return digest, result


def test_project_header_golden(templates, golden_dir):
    tpl = templates["notebook.project-header"]
    digest, result = _ensure_golden(tpl, golden_dir)
    expected = _golden_sha(tpl.id, golden_dir)
    assert digest == expected
    assert result.preview_png == result.print_png


def test_computer_asset_golden(templates, golden_dir):
    tpl = templates["computers.asset-standard"]
    digest, result = _ensure_golden(tpl, golden_dir)
    expected = _golden_sha(tpl.id, golden_dir)
    assert digest == expected


def test_preview_print_parity(templates):
    tpl = templates["notebook.project-header"]
    result = render_label(tpl, tpl.sample_data)
    assert result.preview_png == result.print_png


def test_overflow_shrink(templates):
    tpl = templates["notebook.project-header"]
    data = {**tpl.sample_data, "title": "A" * 40}
    result = render_label(tpl, data)
    assert len(result.print_png) > 100


@pytest.mark.skipif(not HAS_ZXING, reason="zxingcpp optional for QR decode test")
def test_qr_decodes(templates):
    tpl = templates["notebook.project-header"]
    result = render_label(tpl, tpl.sample_data)
    img = Image.open(__import__("io").BytesIO(result.print_png))
    codes = zxingcpp.read_barcodes(img)
    assert any("FP-001" in c.text for c in codes)


def test_qr_render_non_empty(templates):
    tpl = templates["notebook.project-header"]
    result = render_label(tpl, tpl.sample_data)
    assert result.print_png[:8] == b"\x89PNG\r\n\x1a\n"