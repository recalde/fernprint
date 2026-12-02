from io import BytesIO
from xml.etree import ElementTree

import pytest
from fernprint_rendering.pipeline import render_label
from PIL import Image


def test_selected_entries_and_icons_render_together(templates):
    template = templates["journal.labels"]
    data = {
        "title": "My <journal>",
        "entries": [
            {"title": "Today's win", "body": "Made time for A & B", "icon": "star"},
            {"title": "A memory", "body": "A walk outside", "icon": "heart"},
        ],
        "writing_lines": True,
    }
    result = render_label(template, data)
    ElementTree.fromstring(result.svg)
    assert "Today's win" in result.svg
    assert "A memory" in result.svg
    assert "Made time for A &amp; B" in result.svg
    assert "My &lt;journal&gt;" in result.svg
    assert "stroke-dasharray" in result.svg
    assert "scale(" in result.svg
    assert Image.open(BytesIO(result.print_png)).mode == "1"


def test_sheet_grows_with_selected_content_and_writing_lines(templates):
    template = templates["inspiration.collection"]
    entry = {"title": "Start small", "body": "One step at a time", "icon": "leaf"}
    short = render_label(template, {"entries": [entry]})
    more = render_label(template, {"entries": [entry, entry]})
    ruled = render_label(template, {"entries": [entry], "writing_lines": True})
    long = render_label(template, {"entries": [{**entry, "body": "A useful reminder " * 20}]})
    assert short.height_dots < more.height_dots
    assert short.height_dots < ruled.height_dots
    assert short.height_dots < long.height_dots


@pytest.mark.parametrize(
    "entries",
    [
        [],
        "not a list",
        ["not a label"],
        [{"title": ""}],
        [{"title": "x", "body": 42}],
        [{"title": "x"}] * 21,
        [{"title": "x" * 121}],
        [{"title": "x", "body": "x" * 501}],
    ],
)
def test_invalid_entries_fail_before_rendering(templates, entries):
    with pytest.raises(ValueError):
        render_label(templates["journal.labels"], {"entries": entries})


def test_overlong_sheet_reports_error_instead_of_clipping(templates):
    entries = [{"title": "A thought", "body": "A long reminder " * 30}] * 20
    with pytest.raises(ValueError, match="too long"):
        render_label(templates["journal.labels"], {"entries": entries, "writing_lines": True})


def test_new_list_options_have_actual_checkbox_rows(templates):
    for template_id in ("lists.ideas", "lists.tasks"):
        template = templates[template_id]
        result = render_label(template, {"title": "My list", "items": "[x] First\nSecond\n"})
        assert "First" in result.svg
        assert "Second" in result.svg
        assert 'stroke-linecap="round"' in result.svg
