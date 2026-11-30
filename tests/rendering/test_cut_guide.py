from io import BytesIO

from PIL import Image

from fernprint_rendering.pipeline import render_label


def _ink_rows(im: Image.Image) -> list[int]:
    width, height = im.size
    rows = []
    for y in range(height):
        if any(im.getpixel((x, y)) == 0 for x in range(0, width, 3)):
            rows.append(y)
    return rows


def test_label_ends_with_a_dotted_cut(templates):
    tpl = templates["computers.asset-standard"]
    result = render_label(tpl, tpl.sample_data)
    im = Image.open(BytesIO(result.print_png)).convert("1")
    rows = _ink_rows(im)
    assert rows
    cut = rows[-1]
    # Content, then a blank gap, then the dotted cut, then a matching gap.
    gap_before = next(cut - y for y in reversed(rows) if cut - y > 5)
    assert gap_before > 20
    assert im.height - 1 - cut > 20
    # Light dots: the cut row is not a solid bar.
    black = sum(1 for x in range(im.width) if im.getpixel((x, cut)) == 0)
    assert 10 < black < im.width // 2
