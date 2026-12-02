"""Pydantic v1-style template schema (schema_version=1)."""

from __future__ import annotations

from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class FieldType(str, Enum):
    TEXT = "text"
    MULTILINE = "multiline"
    NUMBER = "number"
    DATE = "date"
    ENUM = "enum"
    BOOL = "bool"
    RECORD_REF = "record_ref"
    QR = "qr"
    REPEATING_GROUP = "repeating_group"


class BoxMM(BaseModel):
    x: float
    y: float
    width: float
    height: float


class TemplateField(BaseModel):
    key: str
    type: FieldType
    label: str
    required: bool = False
    validation: dict[str, Any] | None = None
    default: Any | None = None
    show_when: dict[str, Any] | None = None
    options: list[str] | None = None  # for enum


class MediaSpec(BaseModel):
    supported_widths_mm: list[float]
    default_height_mm: float
    min_height_mm: float
    max_height_mm: float


class TextElement(BaseModel):
    type: Literal["text", "multiline"] = "text"
    field: str
    box: BoxMM
    font: str = "sans"
    size_mm: float = 4.0
    weight: Literal["normal", "bold"] = "normal"
    align: Literal["left", "center", "right"] = "left"
    overflow: Literal["wrap", "shrink", "expand_height", "truncate", "error"] = "truncate"
    fill: Literal["black", "white"] = "black"


class RuleElement(BaseModel):
    type: Literal["rule"] = "rule"
    orientation: Literal["horizontal", "vertical"] = "horizontal"
    thickness_mm: float = 0.3
    box: BoxMM
    dotted: bool = False


class RectElement(BaseModel):
    type: Literal["rect", "round_rect"] = "rect"
    box: BoxMM
    radius_mm: float = 0.0
    stroke: bool = True
    fill: bool = False
    ink: Literal["black", "white"] = "black"


class IconElement(BaseModel):
    type: Literal["icon"] = "icon"
    name: str
    box: BoxMM


class GraphicElement(BaseModel):
    type: Literal["graphic"] = "graphic"
    name: str
    box: BoxMM


class QrElement(BaseModel):
    type: Literal["qr"] = "qr"
    field: str
    box: BoxMM
    ec_level: Literal["L", "M", "Q", "H"] = "M"


class GroupElement(BaseModel):
    type: Literal["group"] = "group"
    children: list[LayoutElement] = Field(default_factory=list)
    if_field: str | None = None


class RepeatingElement(BaseModel):
    type: Literal["repeating"] = "repeating"
    field: str
    row_layout: list[LayoutElement] = Field(default_factory=list)


class WritingLinesElement(BaseModel):
    type: Literal["writing_lines"] = "writing_lines"
    box: BoxMM
    line_count: int = 3


class ChecklistElement(BaseModel):
    type: Literal["checklist"] = "checklist"
    field: str
    box: BoxMM
    row_mm: float = 6.2
    min_rows: int = 1
    size_mm: float = 3.5


class StickerEntriesElement(BaseModel):
    """A stack of editable labels sharing a continuous sticker."""

    type: Literal["sticker_entries"] = "sticker_entries"
    field: str = "entries"
    writing_lines_field: str = ""
    box: BoxMM


class PlateElement(BaseModel):
    """A finished 1-bit sticker plate. `name` is a fixed picture; `field` picks one."""

    type: Literal["plate"] = "plate"
    field: str = ""
    name: str = ""
    pack: str
    box: BoxMM


class BreakerGridElement(BaseModel):
    type: Literal["breaker_grid"] = "breaker_grid"
    rows_field: str = "rows"
    left_field: str = "left"
    right_field: str = "right"
    numbering_field: str = "numbering"
    box: BoxMM
    row_mm: float = 6.4


LayoutElement = (
    TextElement
    | RuleElement
    | RectElement
    | IconElement
    | GraphicElement
    | QrElement
    | GroupElement
    | RepeatingElement
    | WritingLinesElement
    | ChecklistElement
    | StickerEntriesElement
    | BreakerGridElement
    | PlateElement
)


class TemplateDefinition(BaseModel):
    id: str
    schema_version: Literal[1] = 1
    template_version: str
    name: str
    description: str
    category: str
    tags: list[str] = Field(default_factory=list)
    media: MediaSpec
    fields: list[TemplateField]
    sample_data: dict[str, Any]
    styles: list[str]
    layout: list[LayoutElement]

    @field_validator("schema_version")
    @classmethod
    def only_v1(cls, v: int) -> int:
        if v != 1:
            raise ValueError("Only schema_version 1 is supported")
        return v


GroupElement.model_rebuild()
TemplateDefinition.model_rebuild()