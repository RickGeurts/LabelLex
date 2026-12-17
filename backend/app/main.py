"""FastAPI app entrypoint. v0 spike: SQLite, single hardcoded user, no auth.

Run from repo root:
    .venv\\Scripts\\python.exe -m uvicorn app.main:app --reload --app-dir backend
"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from .config import settings
from .db import Base, SessionLocal, engine, run_lightweight_migrations
from .routers import (
    annotations,
    attributes,
    categories,
    documents,
    labels,
    projects,
    publish,
    relations,
    search,
    structure,
    suggestions,
)
from .seed import seed


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    run_lightweight_migrations()
    with SessionLocal() as db:
        seed(db)
    yield


app = FastAPI(title="LabelLex", version="0.0.1", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(projects.router)
app.include_router(labels.router)
app.include_router(attributes.router)
app.include_router(categories.router)
app.include_router(documents.router)
app.include_router(annotations.router)
app.include_router(relations.router)
app.include_router(search.router)
app.include_router(structure.router)
app.include_router(suggestions.router)
app.include_router(publish.router)


@app.get("/api/health", tags=["meta"])
def health() -> dict[str, str]:
    return {"status": "ok"}


_dist = settings.frontend_dist_dir.resolve()
if (_dist / "index.html").is_file():

    # Registered last so every /api route wins; unknown paths fall back to
    # index.html because the SPA uses BrowserRouter (deep links must load it).
    @app.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str) -> FileResponse:
        if full_path == "api" or full_path.startswith("api/"):
            raise HTTPException(status_code=404)
        candidate = (_dist / full_path).resolve()
        if full_path and candidate.is_file() and candidate.is_relative_to(_dist):
            return FileResponse(candidate)
        return FileResponse(_dist / "index.html")
