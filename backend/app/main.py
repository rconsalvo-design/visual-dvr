from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
import os
import traceback

from app.config import get_settings
from app.routers import canvases, assets, asset_types, interference, dvr

settings = get_settings()

app = FastAPI(
    title="Visual DVR API",
    description="API for the Visual DVR Safety Management System",
    version="1.0.0"
)

# Global exception handler for debugging
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    error_detail = traceback.format_exc()
    print(f"ERROR: {error_detail}")
    return JSONResponse(
        status_code=500,
        content={"detail": str(exc), "traceback": error_detail}
    )

# CORS configuration
origins = settings.cors_origins.split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create uploads directory if it doesn't exist
os.makedirs(settings.upload_dir, exist_ok=True)

# Mount static files for uploaded images
app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")

# Include routers
app.include_router(canvases.router, prefix=settings.api_prefix, tags=["Canvases"])
app.include_router(assets.router, prefix=settings.api_prefix, tags=["Smart Assets"])
app.include_router(asset_types.router, prefix=settings.api_prefix, tags=["Asset Types"])
app.include_router(interference.router, prefix=settings.api_prefix, tags=["Interference"])
app.include_router(dvr.router, prefix=settings.api_prefix, tags=["DVR Documents"])


@app.get("/")
async def root():
    return {
        "message": "Visual DVR API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}
