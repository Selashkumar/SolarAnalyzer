"""
FastAPI Application Entry Point
--------------------------------
Solar Site Analyzer API — Datasee.AI Technical Assessment
"""
import logging
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from .config import get_settings
from .database import engine, Base
from .routers import sites, analyze, statistics, export

logger = logging.getLogger("solar_analyzer")
settings = get_settings()

# Create all database tables on startup (if they don't already exist)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="""
## Solar Panel Site Analyzer API

Backend service for analyzing potential solar panel installation sites using spatial data.

### Features
- **Site Management**: Browse & upload spatial datasets (CSV, JSON, GeoJSON)
- **Suitability Scoring**: Multi-factor scoring algorithm based on solar irradiance,
  land area, grid proximity, terrain slope, and infrastructure access
- **Custom Analysis**: Recalculate scores with user-defined weight priorities
- **Statistics**: Aggregated analytics and score distributions
- **Export**: Download results as CSV or JSON
    """,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(SQLAlchemyError)
async def sqlalchemy_exception_handler(request: Request, exc: SQLAlchemyError):
    """Return safe database error response without leaking SQL internals."""
    logger.error("Database error on %s %s: %s", request.method, request.url.path, exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "A database error occurred while processing the request."},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    """Catch-all handler preventing raw stack traces from reaching API clients."""
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected internal server error occurred."},
    )


app.include_router(sites.router)
app.include_router(analyze.router)
app.include_router(statistics.router)
app.include_router(export.router)


@app.get("/", tags=["Health"])
def root():
    """Health check endpoint."""
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
def health_check():
    """Kubernetes/Docker health probe."""
    return {"status": "healthy"}
