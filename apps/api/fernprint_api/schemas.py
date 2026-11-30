from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class TemplateSummary(BaseModel):
    id: str
    name: str
    description: str
    category: str
    tags: list[str]
    template_version: str
    thumbnail_url: str


class TemplateDetail(BaseModel):
    id: str
    name: str
    description: str
    category: str
    tags: list[str]
    template_version: str
    fields: list[dict[str, Any]]
    sample_data: dict[str, Any]
    styles: list[str]


class RenderRequest(BaseModel):
    template_id: str
    template_version: str | None = None
    data: dict[str, Any]
    style: str | None = None


class RenderResponse(BaseModel):
    artifact_id: str
    checksum: str
    width_dots: int
    height_dots: int
    preview_url: str


class PrintJobCreate(BaseModel):
    template_id: str
    template_version: str | None = None
    data: dict[str, Any]
    printer_id: str | None = None
    copy_count: int = Field(default=1, ge=1, le=10)
    idempotency_key: str | None = None


class PrintJobSummary(BaseModel):
    id: str
    template_id: str
    template_version: str
    state: str
    printer_id: str
    copy_count: int
    created_at: str
    preview_url: str | None
    error: str | None = None