"""The nominal 80 mm roll has only 864 dots (73.152 mm) in its media profile."""

from fernprint_rendering.layout import flatten_elements
from fernprint_rendering.media import default_media_profile


def test_project_header_elements_fit_printable_width(templates):
    template = templates["notebook.project-header"]
    width = default_media_profile().printable_width_mm
    for element in flatten_elements(template.layout, template.sample_data):
        box = element.box
        assert box.x >= 0 and box.x + box.width <= width, element
