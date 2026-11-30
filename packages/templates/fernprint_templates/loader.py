from __future__ import annotations

from pathlib import Path

import yaml

from fernprint_templates.schema import TemplateDefinition


def _parse_element(raw: dict) -> dict:
    """Recursively parse layout elements for nested groups."""
    return raw


def load_template(path: Path) -> TemplateDefinition:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return TemplateDefinition.model_validate(data)


def discover_template_paths(root: Path) -> list[Path]:
    return sorted(root.glob("**/*.yaml"))


def load_all_templates(root: Path) -> dict[str, TemplateDefinition]:
    out: dict[str, TemplateDefinition] = {}
    for path in discover_template_paths(root):
        tpl = load_template(path)
        out[tpl.id] = tpl
    return out