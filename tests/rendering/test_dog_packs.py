from fernprint_rendering.pipeline import render_label


PACKS = [
    "dogs.photo",
    "dogs.engraving",
    "dogs.cartoon",
    "dogs.newspaper",
    "dogs.charcoal",
]
WORDS = ["None", "Dog name", "Encouragement", "Joke"]


def test_dog_packs_render(templates):
    for tid in PACKS:
        tpl = templates[tid]
        result = render_label(tpl, tpl.sample_data)
        assert result.width_dots == 864
        assert result.preview_png == result.print_png
        assert len(result.print_png) > 1500


def test_caption_choices_change_the_sheet(templates):
    for tid in PACKS:
        tpl = templates[tid]
        field = tpl.fields[0]
        assert field.key == "caption"
        assert field.options == WORDS
        checksums = [render_label(tpl, {"caption": words}).checksum for words in WORDS]
        assert len(set(checksums)) == len(WORDS)
