from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from fernprint_api.db import get_session
from fernprint_api.models import PrintJob, RenderArtifact
from fernprint_api.schemas import PrintJobCreate, PrintJobSummary
from fernprint_api.services.job_service import create_print_job
from fernprint_api.template_store import get_template

router = APIRouter(prefix="/print-jobs", tags=["print-jobs"])


@router.post("", response_model=PrintJobSummary)
async def create_job(
    body: PrintJobCreate, session: AsyncSession = Depends(get_session)
) -> PrintJobSummary:
    if get_template(body.template_id) is None:
        raise HTTPException(404, "template not found")
    try:
        job = await create_print_job(
            session,
            template_id=body.template_id,
            data=body.data,
            template_version=body.template_version,
            printer_id=body.printer_id,
            copy_count=body.copy_count,
            idempotency_key=body.idempotency_key,
        )
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return await _to_summary(session, job)


@router.get("", response_model=list[PrintJobSummary])
async def list_jobs(session: AsyncSession = Depends(get_session)) -> list[PrintJobSummary]:
    rows = (await session.execute(select(PrintJob).order_by(PrintJob.created_at.desc()))).scalars()
    out: list[PrintJobSummary] = []
    for job in rows:
        out.append(await _to_summary(session, job))
    return out


async def _to_summary(session: AsyncSession, job: PrintJob) -> PrintJobSummary:
    art = await session.get(RenderArtifact, job.artifact_id)
    preview = f"/api/v1/artifacts/{job.artifact_id}/preview.png" if art else None
    return PrintJobSummary(
        id=job.id,
        template_id=job.template_id,
        template_version=job.template_version,
        state=job.state,
        printer_id=job.printer_id,
        copy_count=job.copy_count,
        created_at=job.created_at.isoformat(),
        preview_url=preview,
        error=job.error,
    )