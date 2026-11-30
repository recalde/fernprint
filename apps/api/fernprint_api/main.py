from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from fernprint_api.bootstrap_previews import ensure_template_previews
from fernprint_api.db import Base, engine
from fernprint_api.routes import api_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    ensure_template_previews()
    yield


app = FastAPI(title="FernPrint API", version="0.1.0", lifespan=lifespan)
app.include_router(api_router)

_web_dist = Path(__file__).resolve().parents[2] / "web" / "dist"
if _web_dist.is_dir():
    app.mount("/", StaticFiles(directory=_web_dist, html=True), name="web")


def run() -> None:
    import uvicorn

    from fernprint_api.config import settings

    uvicorn.run(
        "fernprint_api.main:app",
        host=settings.host,
        port=settings.port,
        reload=False,
    )