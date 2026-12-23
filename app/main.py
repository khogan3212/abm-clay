import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse

from app.auth import require_token
from app.config import settings
from app.routes import admin, clay
from app.signals import list_loaded_signals

logging.basicConfig(
    level=settings.log_level.upper(),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    loaded = list_loaded_signals()
    log.info("startup complete. signal contexts loaded: %s", loaded or "(none — only stubs)")
    if not settings.service_token:
        log.warning("SERVICE_TOKEN is not set: anyone who can reach this service can use it")
    yield


# FastAPI's own docs pages are open to everyone, so they are off and replaced below.
app = FastAPI(title="ABM Clay", version="0.1.0", lifespan=lifespan, openapi_url=None)
app.include_router(clay.router, dependencies=[Depends(require_token)])
app.include_router(admin.router, dependencies=[Depends(require_token)])


@app.get("/openapi.json", include_in_schema=False, dependencies=[Depends(require_token)])
def openapi() -> dict:
    return app.openapi()


@app.get("/docs", include_in_schema=False, dependencies=[Depends(require_token)])
def docs() -> HTMLResponse:
    return get_swagger_ui_html(openapi_url="/openapi.json", title=app.title)


@app.get("/health")
def health() -> dict:
    return {"ok": True, "signals_loaded": list_loaded_signals()}
