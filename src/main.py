"""Main FastAPI Application Entrypoint."""

import os
import time
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from src.api.routes import router as api_router
from src.compiler.typst_compiler import TypstCompiler
from src.config import settings
from src.models.api import HealthResponse, TypstCompilerStatus

start_time = time.time()

app = FastAPI(
    title="Resume Builder Microservice",
    description="High-performance internal AI service for Reverse Recruiting as a Service (be-jobseeker)",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

static_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")
if os.path.exists(static_path):
    app.mount("/static", StaticFiles(directory=static_path), name="static")


@app.get("/", include_in_schema=False)
async def serve_ui():
    """Serves the minimal test UI."""
    index_file = os.path.join(static_path, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)
    return {"message": "Resume Builder Service Running. Visit /docs for Swagger UI."}


@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check() -> HealthResponse:
    """Unauthenticated health check endpoint."""
    compiler = TypstCompiler()
    uptime = round(time.time() - start_time, 2)
    return HealthResponse(
        status="ok",
        uptime_seconds=uptime,
        typst_compiler=TypstCompilerStatus(
            available=compiler.is_available(),
            version=compiler.get_version(),
        ),
    )


app.include_router(api_router)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("src.main:app", host=settings.HOST, port=settings.PORT, reload=True)
