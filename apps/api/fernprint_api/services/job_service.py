from __future__ import annotations

import asyncio
import json
from pathlib import Path

from fernprint_api.config import settings
from fernprint_api.models import PrintJob, PrintJobState
from fernprint_api.paths import resolve_data_path
from fernprint_api.services.render_service import create_render
from fernprint_api.template_store import get_template
from fernprint_printer_drivers.orgbro import X3_PRINTER_ID, OrgbroX3Driver
from fernprint_printer_drivers.virtual import VirtualPrinterDriver
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


def _virtual_dir() -> Path:
    return resolve_data_path(settings.virtual_print_dir)


_x3_gate = asyncio.Lock()
_x3_inflight: dict[str, asyncio.Future[str]] = {}


def _x3_key(template_id: str, data: dict) -> str:
    return template_id + "\n" + json.dumps(data, sort_keys=True, default=str)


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

    if printer_id == X3_PRINTER_ID:
        return await _create_x3_once(
            session,
            template_id=template_id,
            data=data,
            template_version=template_version,
            printer_id=printer_id,
            copy_count=copy_count,
            idempotency_key=idempotency_key,
        )

    return await _create_and_run(
        session,
        template_id=template_id,
        data=data,
        template_version=template_version,
        printer_id=printer_id,
        copy_count=copy_count,
        idempotency_key=idempotency_key,
    )


async def _create_x3_once(
    session: AsyncSession,
    *,
    template_id: str,
    data: dict,
    template_version: str | None,
    printer_id: str,
    copy_count: int,
    idempotency_key: str | None,
) -> PrintJob:
    """One physical copy while an identical X3 job is already on the printer."""
    key = _x3_key(template_id, data)
    async with _x3_gate:
        holder = _x3_inflight.get(key)
        if holder is None:
            holder = asyncio.get_running_loop().create_future()
            _x3_inflight[key] = holder
            owner = True
        else:
            owner = False
    if not owner:
        job_id = await holder
        found = await session.get(PrintJob, job_id)
        if found is not None:
            return found
    try:
        job = await _create_and_run(
            session,
            template_id=template_id,
            data=data,
            template_version=template_version,
            printer_id=printer_id,
            copy_count=copy_count,
            idempotency_key=idempotency_key,
        )
    except Exception as exc:
        if owner and not holder.done():
            holder.set_exception(exc)
        raise
    else:
        if owner and not holder.done():
            holder.set_result(job.id)
        return job
    finally:
        if owner:
            async with _x3_gate:
                if _x3_inflight.get(key) is holder:
                    _x3_inflight.pop(key, None)


async def _create_and_run(
    session: AsyncSession,
    *,
    template_id: str,
    data: dict,
    template_version: str | None,
    printer_id: str,
    copy_count: int,
    idempotency_key: str | None,
) -> PrintJob:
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

    if job.printer_id == X3_PRINTER_ID:
        await _execute_x3(session, job, artifact.print_path)
    else:
        await _execute_virtual(session, job, artifact.print_path)
    return job


def _x3_driver() -> OrgbroX3Driver:
    return OrgbroX3Driver(
        ssh_target=settings.x3_ssh_target,
        mac=settings.x3_mac,
        remote_dir=settings.x3_remote_dir,
        identity=settings.x3_ssh_identity or None,
        transport=settings.x3_transport,
        adapter=settings.x3_adapter,
        script_path=str(settings.x3_script_path),
    )


def list_printers() -> list[dict[str, str]]:
    printers = [{"id": "virtual:default", "name": "Virtual printer", "kind": "virtual"}]
    driver = _x3_driver()
    if X3_PRINTER_ID in driver.discover():
        printers.append(
            {
                "id": X3_PRINTER_ID,
                "name": "ORGBRO X3 (devlab-01)"
                if settings.x3_transport == "local"
                else "ORGBRO X3 (SSH)",
                "kind": "orgbro-x3",
            }
        )
    return printers


async def _execute_x3(session: AsyncSession, job: PrintJob, print_path: str) -> None:
    driver = _x3_driver()
    job.state = PrintJobState.SENDING.value
    await session.commit()
    outcome = driver.print_raster(job.printer_id, Path(print_path), job.copy_count)
    if outcome.success:
        job.state = PrintJobState.SENT.value
        job.error = None
    elif outcome.message.startswith("uncertain"):
        job.state = PrintJobState.UNCERTAIN.value
        job.error = outcome.message
    else:
        job.state = PrintJobState.FAILED.value
        job.error = outcome.message
    await session.commit()
    await session.refresh(job)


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
