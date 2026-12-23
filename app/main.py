import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI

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


app = FastAPI(title="ABM Clay", version="0.1.0", lifespan=lifespan)
app.include_router(clay.router, dependencies=[Depends(require_token)])
app.include_router(admin.router, dependencies=[Depends(require_token)])


@app.get("/health")
def health() -> dict:
    return {"ok": True, "signals_loaded": list_loaded_signals()}
