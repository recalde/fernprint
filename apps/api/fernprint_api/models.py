from __future__ import annotations

import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from fernprint_api.db import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class PrintJobState(str, enum.Enum):
    QUEUED = "QUEUED"
    SENDING = "SENDING"
    SENT = "SENT"
    CONFIRMED = "CONFIRMED"
    FAILED = "FAILED"
    UNCERTAIN = "UNCERTAIN"


class Template(Base):
    __tablename__ = "template"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    name: Mapped[str] = mapped_column(String(256))
    category: Mapped[str] = mapped_column(String(64))


class TemplateVersion(Base):
    __tablename__ = "template_version"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    template_id: Mapped[str] = mapped_column(ForeignKey("template.id"))
    template_version: Mapped[str] = mapped_column(String(32))
    content_json: Mapped[str] = mapped_column(Text)


class RenderArtifact(Base):
    __tablename__ = "render_artifact"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    checksum: Mapped[str] = mapped_column(String(64))
    width_dots: Mapped[int] = mapped_column(Integer)
    height_dots: Mapped[int] = mapped_column(Integer)
    preview_path: Mapped[str] = mapped_column(String(512))
    print_path: Mapped[str] = mapped_column(String(512))
    svg_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class PrintJob(Base):
    __tablename__ = "print_job"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True, unique=True)
    template_id: Mapped[str] = mapped_column(String(128))
    template_version: Mapped[str] = mapped_column(String(32))
    input_json: Mapped[str] = mapped_column(Text)
    artifact_id: Mapped[str] = mapped_column(ForeignKey("render_artifact.id"))
    state: Mapped[str] = mapped_column(String(32), default=PrintJobState.QUEUED.value)
    printer_id: Mapped[str] = mapped_column(String(128))
    copy_count: Mapped[int] = mapped_column(Integer, default=1)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)

    artifact: Mapped[RenderArtifact] = relationship("RenderArtifact")