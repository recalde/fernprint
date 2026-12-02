from __future__ import annotations

import json
import re

from fastapi import APIRouter, HTTPException

from fernprint_api.config import settings
from fernprint_api.paths import resolve_data_path

router = APIRouter(prefix="/computers", tags=["computers"])

_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9.+-]*")


def load_computers() -> list[dict]:
    path = resolve_data_path(settings.computers_dir) / "catalog.json"
    if not path.is_file():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise HTTPException(500, "computer catalog is not a list")
    return [_decorate(row) for row in data]


def _decorate(row: dict) -> dict:
    fields = dict(row.get("fields") or {})
    hostname = str(fields.get("hostname") or row.get("name") or "")
    kicker, mark = _poster_parts(hostname)
    maker = str(fields.get("manufacturer") or "").strip()
    model = str(fields.get("model") or "").strip()
    fields["poster_kicker"] = kicker
    fields["poster_mark"] = mark
    fields["cpu_short"] = _cpu_short(str(fields.get("cpu") or ""))
    fields["tag"] = _tag(str(fields.get("os_role") or ""))
    fields["maker_model"] = " ".join(part for part in (maker, model) if part)
    ram = str(fields.get("ram") or "").strip()
    role = str(fields.get("os_role") or "").strip()
    fields["ram_role"] = "  ·  ".join(part for part in (ram, role) if part)
    fields["spec_line"] = " | ".join(part for part in (ram, role) if part)
    fields.setdefault("subtitle", "a 1fern machine")
    fields.setdefault("banner", "1fern")
    fields.setdefault("qr", hostname)
    copy = dict(row)
    copy["fields"] = fields
    return copy


def _poster_parts(hostname: str) -> tuple[str, str]:
    if "-" in hostname:
        prefix, suffix = hostname.rsplit("-", 1)
        if suffix and len(suffix) <= 6:
            return prefix.upper(), suffix
    return "", hostname


def _cpu_short(cpu: str) -> str:
    tokens = [
        token
        for token in _TOKEN.findall(cpu)
        if any(ch.isalpha() for ch in token) and any(ch.isdigit() for ch in token)
    ]
    return tokens[-1] if tokens else cpu


def _tag(os_role: str) -> str:
    text = os_role.lower()
    if "proxmox" in text:
        return "SERVER"
    if "home assistant" in text:
        return "HOME"
    if "raspberry" in text or text.strip() == "desktop":
        return "PI"
    if "dsm" in text:
        return "NAS"
    if "ubuntu" in text or "arch" in text:
        return "LINUX"
    return "LAB"


@router.get("")
def list_computers() -> list[dict]:
    return load_computers()
