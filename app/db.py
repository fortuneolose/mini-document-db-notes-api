from __future__ import annotations

from typing import Any

from app.indexes import INDEX_SPECS
from app.settings import Settings


def create_mongo_client(settings: Settings) -> Any:
    try:
        from pymongo import MongoClient
    except ImportError as exc:
        raise RuntimeError("pymongo is required for MongoDB connections") from exc

    return MongoClient(settings.mongodb_uri, serverSelectionTimeoutMS=settings.mongodb_timeout_ms)


def get_notes_collection(client: Any, settings: Settings) -> Any:
    return client[settings.mongodb_db_name][settings.mongodb_collection_name]


def ensure_indexes(collection: Any) -> None:
    for spec in INDEX_SPECS:
        collection.create_index(spec["keys"], **spec["options"])
