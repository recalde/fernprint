from __future__ import annotations

from typing import Any

from fernprint_templates.schema import TemplateDefinition, TemplateField


def validate_field_values(template: TemplateDefinition, data: dict[str, Any]) -> dict[str, Any]:
    resolved: dict[str, Any] = {}
    errors: list[str] = []

    for field in template.fields:
        if not _field_visible(field, data):
            continue
        raw = data.get(field.key, field.default)
        if raw is None and field.required:
            errors.append(f"{field.key} is required")
            continue
        if raw is None:
            continue
        resolved[field.key] = _coerce_value(field, raw, errors)

    if errors:
        raise ValueError("; ".join(errors))
    return resolved


def _field_visible(field: TemplateField, data: dict[str, Any]) -> bool:
    if not field.show_when:
        return True
    for key, expected in field.show_when.items():
        if data.get(key) != expected:
            return False
    return True


def _coerce_value(field: TemplateField, raw: Any, errors: list[str]) -> Any:
    if field.type.value == "bool":
        return bool(raw)
    if field.type.value == "number":
        try:
            return float(raw)
        except (TypeError, ValueError):
            errors.append(f"{field.key} must be a number")
            return raw
    if field.type.value == "repeating_group":
        return _sticker_entries(field, raw, errors)
    text = str(raw)
    max_len = None
    if field.validation:
        max_len = field.validation.get("max_length")
    if max_len and len(text) > max_len:
        errors.append(f"{field.key} exceeds max_length {max_len}")
    if field.type.value == "enum" and field.options and text not in field.options:
        errors.append(f"{field.key} must be one of {field.options}")
    return text


def _sticker_entries(field: TemplateField, raw: Any, errors: list[str]) -> list[dict[str, str]]:
    # Repeating groups currently represent editable inspiration / journal entries.
    if not isinstance(raw, list) or not 1 <= len(raw) <= 20:
        errors.append(f"{field.key} must contain between 1 and 20 labels")
        return []
    entries = []
    for index, item in enumerate(raw):
        if not isinstance(item, dict):
            errors.append(f"{field.key}[{index}] must be a label")
            continue
        entry = {}
        for key, limit in (("id", 120), ("title", 120), ("body", 500), ("icon", 40)):
            value = item.get(key, "")
            if not isinstance(value, str) or len(value) > limit:
                errors.append(
                    f"{field.key}[{index}].{key} must be text of at most {limit} characters"
                )
                value = ""
            entry[key] = value
        if not entry["title"].strip():
            errors.append(f"{field.key}[{index}].title is required")
        entries.append(entry)
    return entries
