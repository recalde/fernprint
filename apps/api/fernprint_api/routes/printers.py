from fastapi import APIRouter

from fernprint_api.services.job_service import list_printers

router = APIRouter(tags=["printers"])


@router.get("/printers")
def get_printers() -> list[dict[str, str]]:
    return list_printers()
