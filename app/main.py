from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import api
from app.db import create_mongo_client, ensure_indexes, get_notes_collection
from app.repositories import MongoNotesRepository, NotesRepository
from app.settings import Settings


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = Settings.from_env()
    client = create_mongo_client(settings)
    collection = get_notes_collection(client, settings)
    ensure_indexes(collection)
    app.state.mongo_client = client
    app.state.notes_repository = MongoNotesRepository(collection)
    try:
        yield
    finally:
        client.close()


def create_app(repository: NotesRepository | None = None) -> FastAPI:
    app = FastAPI(
        title="Mini Document Database / Searchable Notes API",
        version="0.1.0",
        lifespan=None if repository else lifespan,
    )

    if repository is not None:
        app.state.notes_repository = repository

    def configured_repository() -> NotesRepository:
        return app.state.notes_repository

    app.dependency_overrides[api.get_repository] = configured_repository
    app.include_router(api.router)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
