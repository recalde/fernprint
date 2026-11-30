from __future__ import annotations

import json

from fastapi import APIRouter, HTTPException

from fernprint_api.config import settings
from fernprint_api.paths import resolve_data_path

router = APIRouter(prefix="/computers", tags=["computers"])


def load_computers() -> list[dict]:
    path = resolve_data_path(settings.computers_dir) / "catalog.json"
    if not path.is_file():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise HTTPException(500, "computer catalog is not a list")
    return data


@router.get("")
def list_computers() -> list[dict]:
    return load_computers()
