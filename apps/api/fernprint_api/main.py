from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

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


class StudioFiles(StaticFiles):
    async def get_response(self, path: str, scope):
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as exc:
            if exc.status_code != 404 or not (
                path == "history" or path.startswith(("studio/", "edit/"))
            ):
                raise
            return await super().get_response("index.html", scope)


_web_dist = Path(__file__).resolve().parents[2] / "web" / "dist"
if _web_dist.is_dir():
    app.mount("/", StudioFiles(directory=_web_dist, html=True), name="web")


def run() -> None:
    import uvicorn

    from fernprint_api.config import settings

    uvicorn.run(
        "fernprint_api.main:app",
        host=settings.host,
        port=settings.port,
        reload=False,
    )
