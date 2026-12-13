from fastapi import FastAPI, status
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.base import BaseHTTPMiddleware

from app.dependencies import check_postgres, check_redis
from app.routes.datasets import router as datasets_router
from app.routes.conversions import router as conversions_router
from app.routes.jobs import router as jobs_router
from app.routes.predictions import router as predictions_router
from app.routes.ui import router as ui_router
from app.routes.auth import router as auth_router
from app.middleware import request_context_middleware

app = FastAPI(
    title="IA segura",
    version="0.2.0",
    docs_url=None,
    redoc_url=None,
)

app.include_router(datasets_router)
app.include_router(conversions_router)
app.include_router(jobs_router)
app.include_router(predictions_router)
app.include_router(ui_router)
app.include_router(auth_router)
app.mount("/static", StaticFiles(directory="app/static"), name="static")
app.add_middleware(BaseHTTPMiddleware, dispatch=request_context_middleware)

@app.get("/health/live")
def health_live() -> dict[str, str]:
    return {"status": "alive"}

@app.get("/health/ready")
def health_ready() -> JSONResponse:
    dependencies = {
        "postgresql": check_postgres(),
        "redis": check_redis(),
    }
    ready = all(dependencies.values())
    payload = {
        "status": "ready" if ready else "degraded",
        "dependencies": dependencies,
    }
    return JSONResponse(
        status_code=status.HTTP_200_OK if ready else status.HTTP_503_SERVICE_UNAVAILABLE,
        content=payload,
    )