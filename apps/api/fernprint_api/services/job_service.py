from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from fernprint_printer_drivers.virtual import VIRTUAL_PRINTER_ID, VirtualPrinterDriver

from fernprint_api.config import settings
from fernprint_api.models import PrintJob, PrintJobState
from fernprint_api.paths import resolve_data_path
from fernprint_api.services.render_service import create_render
from fernprint_api.template_store import get_template


def _virtual_dir() -> Path:
    return resolve_data_path(settings.virtual_print_dir)


async def create_print_job(
    session: AsyncSession,
    *,
    template_id: str,
    data: dict,
    template_version: str | None,
    printer_id: str | None,
    copy_count: int,
    idempotency_key: str | None,
) -> PrintJob:
    printer_id = printer_id or settings.default_printer_id

    if idempotency_key:
        existing = await session.scalar(
            select(PrintJob).where(PrintJob.idempotency_key == idempotency_key)
        )
        if existing:
            return existing

    tpl = get_template(template_id)
    ver = template_version or (tpl.template_version if tpl else "1.0.0")
    artifact = await create_render(session, template_id, data, template_version=ver)
    job = PrintJob(
        template_id=template_id,
        template_version=ver,
        input_json=json.dumps(data),
        artifact_id=artifact.id,
        state=PrintJobState.QUEUED.value,
        printer_id=printer_id,
        copy_count=copy_count,
        idempotency_key=idempotency_key,
    )
    session.add(job)
    await session.commit()
    await session.refresh(job)

    await _execute_virtual(session, job, artifact.print_path)
    return job


async def _execute_virtual(session: AsyncSession, job: PrintJob, print_path: str) -> None:
    driver = VirtualPrinterDriver(_virtual_dir())
    job.state = PrintJobState.SENDING.value
    await session.commit()
    outcome = driver.print_raster(job.printer_id, Path(print_path), job.copy_count)
    if outcome.success:
        job.state = PrintJobState.CONFIRMED.value
        job.error = None
    else:
        job.state = PrintJobState.FAILED.value
        job.error = outcome.message
    await session.commit()
    await session.refresh(job)