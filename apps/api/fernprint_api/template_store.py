from __future__ import annotations

import json
from pathlib import Path

from fernprint_templates import load_all_templates
from fernprint_templates.schema import TemplateDefinition

from fernprint_api.config import settings
from fernprint_api.paths import resolve_data_path

_cache: dict[str, TemplateDefinition] | None = None


def get_builtin_templates() -> dict[str, TemplateDefinition]:
    global _cache
    if _cache is None:
        root = resolve_data_path(settings.templates_dir)
        _cache = load_all_templates(root)
    return _cache


def get_template(template_id: str) -> TemplateDefinition | None:
    return get_builtin_templates().get(template_id)


def template_to_json(tpl: TemplateDefinition) -> str:
    return json.dumps(tpl.model_dump(mode="json"))