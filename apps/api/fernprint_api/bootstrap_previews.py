from __future__ import annotations

from pathlib import Path

from fernprint_rendering.pipeline import render_label, write_artifacts

from fernprint_api.config import settings
from fernprint_api.paths import resolve_data_path
from fernprint_api.template_store import get_builtin_templates


def _preview_dir() -> Path:
    return resolve_data_path(settings.artifact_dir) / "template-previews"


def preview_path_for(template_id: str) -> Path:
    safe = template_id.replace("/", "_")
    return _preview_dir() / f"{safe}.png"


def ensure_template_previews() -> None:
    out_dir = _preview_dir()
    out_dir.mkdir(parents=True, exist_ok=True)
    for tpl in get_builtin_templates().values():
        path = preview_path_for(tpl.id)
        if path.is_file():
            continue
        result = render_label(tpl, tpl.sample_data)
        png = path
        png.write_bytes(result.preview_png)