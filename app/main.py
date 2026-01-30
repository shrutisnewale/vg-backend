from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.core.mongodb import init_indexes
from app.api.routes.health import router as health_router
from app.api.routes.products import router as products_router
from app.api.routes.images import router as images_router
from app.api.routes.analyses import router as analyses_router


def create_app() -> FastAPI:
    app = FastAPI(
        title='Visual Expectation Gap AI (MVP Backend)',
        version='0.1.0',
        openapi_url='/api/v1/openapi.json',
        docs_url='/api/v1/docs',
    )

    # Dev-friendly CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=['*'],
        allow_credentials=True,
        allow_methods=['*'],
        allow_headers=['*'],
    )

    app.include_router(health_router, prefix='/api/v1')
    app.include_router(products_router, prefix='/api/v1')
    app.include_router(images_router, prefix='/api/v1')
    app.include_router(analyses_router, prefix='/api/v1')

    # Static files for local uploads
    upload_dir = Path(settings.UPLOAD_DIR).resolve()
    upload_dir.mkdir(parents=True, exist_ok=True)
    app.mount('/static/uploads', StaticFiles(directory=str(upload_dir)), name='uploads')

    @app.on_event('startup')
    async def _startup():
        await init_indexes()

    return app


app = create_app()
