from pathlib import Path

from fernprint_templates import load_all_templates

ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = ROOT / "templates"


def test_builtin_templates_validate():
    templates = load_all_templates(TEMPLATES)
    assert "notebook.project-header" in templates
    assert "computers.asset-standard" in templates
    assert len(templates) >= 2