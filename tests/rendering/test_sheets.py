from fernprint_rendering.pipeline import render_label
from fernprint_rendering.sheets import _numbers


def test_paired_numbering_is_odd_left_even_right():
    assert _numbers(0, 10, "paired") == (1, 2)
    assert _numbers(9, 10, "paired") == (19, 20)
    assert _numbers(0, 8, "stacked") == (1, 9)


def test_breaker_height_follows_row_count(templates):
    tpl = templates["panel.breakers"]
    short = render_label(tpl, {**tpl.sample_data, "rows": 8})
    tall = render_label(tpl, {**tpl.sample_data, "rows": 10})
    assert tall.height_dots > short.height_dots
    assert "19" in tall.svg
    assert "Kitchen lights" in tall.svg


def test_new_templates_render(templates):
    ids = [
        "computers.plate",
        "lab.port",
        "lab.bin",
        "lab.if-found",
        "notes.checklist",
        "notes.project",
        "notes.shout",
        "notes.qr-card",
        "notes.power",
        "notes.ideas",
        "kitchen.food",
        "kitchen.grocery",
        "panel.breakers",
    ]
    for tid in ids:
        result = render_label(templates[tid], templates[tid].sample_data)
        assert result.width_dots == 864
        assert result.preview_png == result.print_png
        assert len(result.print_png) > 500
