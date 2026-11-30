from fastapi import APIRouter

from fernprint_api.routes.computers import router as computers_router
from fernprint_api.routes.health import router as health_router
from fernprint_api.routes.print_jobs import router as jobs_router
from fernprint_api.routes.printers import router as printers_router
from fernprint_api.routes.render import router as render_router
from fernprint_api.routes.templates import router as templates_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health_router)
api_router.include_router(templates_router)
api_router.include_router(computers_router)
api_router.include_router(render_router)
api_router.include_router(jobs_router)
api_router.include_router(printers_router)