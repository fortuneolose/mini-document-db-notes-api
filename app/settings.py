from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    mongodb_uri: str
    mongodb_db_name: str = "notes_api"
    mongodb_collection_name: str = "notes"
    mongodb_timeout_ms: int = 5_000

    @classmethod
    def from_env(cls) -> "Settings":
        try:
            from dotenv import load_dotenv
        except ImportError:
            pass
        else:
            load_dotenv()

        return cls(
            mongodb_uri=os.getenv("MONGODB_URI", "mongodb://mongo:27017"),
            mongodb_db_name=os.getenv("MONGODB_DB_NAME", "notes_api"),
            mongodb_collection_name=os.getenv("MONGODB_COLLECTION_NAME", "notes"),
            mongodb_timeout_ms=int(os.getenv("MONGODB_TIMEOUT_MS", "5000")),
        )
