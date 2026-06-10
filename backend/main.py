"""Comparador backend — FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.routers.upload import router as upload_router
from backend.routers.columns import router as columns_router
from backend.routers.preview import router as preview_router
from backend.routers.compare import router as compare_router
from backend.routers.export import router as export_router

app = FastAPI(
    title="Comparador de Personal",
    description="API for comparing personnel lists between Excel files.",
    version="0.1.0",
)

# Allow all origins during development (frontend at localhost:5174)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routers
app.include_router(upload_router)
app.include_router(columns_router)
app.include_router(preview_router)
app.include_router(compare_router)
app.include_router(export_router)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.on_event("startup")
async def startup_check():
    """Verify that required dependencies are available."""
    try:
        import pandas  # noqa: F401
        import openpyxl  # noqa: F401
    except ImportError as exc:
        msg = f"Missing dependency: {exc.name}"
        print(f"WARNING: {msg}")
        raise RuntimeError(msg)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("backend.main:app", host="0.0.0.0", port=8001, reload=True)
