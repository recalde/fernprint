from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, Response
from sqlalchemy.ext.asyncio import AsyncSession

from fernprint_api.db import get_session
from fernprint_api.schemas import RenderRequest, RenderResponse
from fernprint_api.services.render_service import create_render
from fernprint_api.template_store import get_template

router = APIRouter(tags=["render"])


@router.get("/artifacts/template-preview/{name}")
async def template_preview_png(name: str) -> FileResponse:
    from fernprint_api.bootstrap_previews import preview_path_for

    path = preview_path_for(name.replace(".png", ""))
    if not path.is_file():
        raise HTTPException(404, "preview not found")
    return FileResponse(path, media_type="image/png")


@router.get("/artifacts/{artifact_id}/preview.png")
async def artifact_preview(artifact_id: str, session: AsyncSession = Depends(get_session)):
    from fernprint_api.models import RenderArtifact

    art = await session.get(RenderArtifact, artifact_id)
    if art is None:
        raise HTTPException(404, "artifact not found")
    return FileResponse(art.preview_path, media_type="image/png")


@router.post("/render/preview", response_model=RenderResponse)
async def render_preview(
    body: RenderRequest, session: AsyncSession = Depends(get_session)
) -> RenderResponse:
    if get_template(body.template_id) is None:
        raise HTTPException(404, "template not found")
    try:
        artifact = await create_render(
            session,
            body.template_id,
            body.data,
            template_version=body.template_version,
            style=body.style,
        )
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return RenderResponse(
        artifact_id=artifact.id,
        checksum=artifact.checksum,
        width_dots=artifact.width_dots,
        height_dots=artifact.height_dots,
        preview_url=f"/api/v1/artifacts/{artifact.id}/preview.png",
    )


@router.post("/render/export")
async def render_export(body: RenderRequest, session: AsyncSession = Depends(get_session)):
    if get_template(body.template_id) is None:
        raise HTTPException(404, "template not found")
    try:
        artifact = await create_render(
            session,
            body.template_id,
            body.data,
            template_version=body.template_version,
            style=body.style,
        )
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return FileResponse(
        artifact.print_path,
        media_type="image/png",
        filename=f"{body.template_id.replace('.', '-')}.png",
    )