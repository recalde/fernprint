from __future__ import annotations

import uuid
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from fernprint_rendering.pipeline import render_label, write_artifacts
from fernprint_templates.schema import TemplateDefinition

from fernprint_api.config import settings
from fernprint_api.models import RenderArtifact
from fernprint_api.paths import resolve_data_path
from fernprint_api.template_store import get_template


def _artifact_root() -> Path:
    root = resolve_data_path(settings.artifact_dir)
    root.mkdir(parents=True, exist_ok=True)
    return root


async def create_render(
    session: AsyncSession,
    template_id: str,
    data: dict,
    *,
    template_version: str | None = None,
    style: str | None = None,
) -> RenderArtifact:
    tpl = get_template(template_id)
    if tpl is None:
        raise KeyError(template_id)
    if template_version and template_version != tpl.template_version:
        raise ValueError("template_version mismatch")
    result = render_label(tpl, data, style=style)
    stem = str(uuid.uuid4())
    paths = write_artifacts(result, _artifact_root() / "renders", stem)
    artifact = RenderArtifact(
        id=stem,
        checksum=result.checksum,
        width_dots=result.width_dots,
        height_dots=result.height_dots,
        preview_path=str(paths["preview"]),
        print_path=str(paths["print"]),
        svg_path=str(paths["svg"]),
    )
    session.add(artifact)
    await session.commit()
    await session.refresh(artifact)
    return artifact