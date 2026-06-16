from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Literal, Protocol
from uuid import uuid4

from app.models import NoteCreate, NoteOut, NoteStatus, NoteUpdate, normalize_tags


class NotFoundError(Exception):
    pass


class InvalidNoteIdError(ValueError):
    pass


@dataclass(frozen=True)
class NoteFilters:
    q: str | None = None
    tags: list[str] | None = None
    status: NoteStatus | None = None
    pinned: bool | None = None
    created_from: datetime | None = None
    created_to: datetime | None = None


@dataclass(frozen=True)
class NoteSort:
    field: Literal["updated_at", "created_at", "title"] = "updated_at"
    direction: Literal["asc", "desc"] = "desc"


class NotesRepository(Protocol):
    def create(self, payload: NoteCreate) -> NoteOut: ...

    def get(self, note_id: str) -> NoteOut: ...

    def list(
        self,
        filters: NoteFilters,
        page: int,
        page_size: int,
        sort: NoteSort,
    ) -> tuple[list[NoteOut], int]: ...

    def update(self, note_id: str, payload: NoteUpdate) -> NoteOut: ...

    def delete(self, note_id: str) -> None: ...


def utc_now() -> datetime:
    return datetime.now(UTC)


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _note_update_dict(payload: NoteUpdate) -> dict[str, Any]:
    return payload.model_dump(exclude_unset=True)


def _matches_filters(note: dict[str, Any], filters: NoteFilters) -> bool:
    tags = normalize_tags(filters.tags or [])
    if filters.q:
        haystack = " ".join(
            [
                note["title"],
                note["body"],
                " ".join(note["tags"]),
                note.get("source") or "",
            ]
        ).lower()
        if filters.q.lower() not in haystack:
            return False

    if tags and not all(tag in note["tags"] for tag in tags):
        return False

    if filters.status and note["status"] != filters.status:
        return False

    if filters.pinned is not None and note["pinned"] is not filters.pinned:
        return False

    if filters.created_from and note["created_at"] < _as_utc(filters.created_from):
        return False

    return not (filters.created_to and note["created_at"] > _as_utc(filters.created_to))


def _sort_key(field: str, note: dict[str, Any]) -> Any:
    value = note[field]
    if isinstance(value, str):
        return value.lower()
    return value


class InMemoryNotesRepository:
    def __init__(self) -> None:
        self._notes: dict[str, dict[str, Any]] = {}

    def create(self, payload: NoteCreate) -> NoteOut:
        now = utc_now()
        note_id = str(uuid4())
        note = payload.model_dump()
        note.update({"id": note_id, "created_at": now, "updated_at": now})
        self._notes[note_id] = note
        return NoteOut(**note)

    def get(self, note_id: str) -> NoteOut:
        note = self._notes.get(note_id)
        if note is None:
            raise NotFoundError(note_id)
        return NoteOut(**note)

    def list(
        self,
        filters: NoteFilters,
        page: int,
        page_size: int,
        sort: NoteSort,
    ) -> tuple[list[NoteOut], int]:
        matches = [note for note in self._notes.values() if _matches_filters(note, filters)]
        matches.sort(
            key=lambda note: _sort_key(sort.field, note),
            reverse=sort.direction == "desc",
        )
        total = len(matches)
        start = (page - 1) * page_size
        page_items = matches[start : start + page_size]
        return [NoteOut(**note) for note in page_items], total

    def update(self, note_id: str, payload: NoteUpdate) -> NoteOut:
        note = self._notes.get(note_id)
        if note is None:
            raise NotFoundError(note_id)

        updates = _note_update_dict(payload)
        if not updates:
            return NoteOut(**note)

        note.update(updates)
        note["updated_at"] = utc_now()
        return NoteOut(**note)

    def delete(self, note_id: str) -> None:
        if self._notes.pop(note_id, None) is None:
            raise NotFoundError(note_id)


class MongoNotesRepository:
    def __init__(self, collection: Any) -> None:
        self.collection = collection

    def create(self, payload: NoteCreate) -> NoteOut:
        now = utc_now()
        document = payload.model_dump()
        document.update({"created_at": now, "updated_at": now})
        result = self.collection.insert_one(document)
        document["_id"] = result.inserted_id
        return self._serialize(document)

    def get(self, note_id: str) -> NoteOut:
        document = self.collection.find_one({"_id": self._object_id(note_id)})
        if document is None:
            raise NotFoundError(note_id)
        return self._serialize(document)

    def list(
        self,
        filters: NoteFilters,
        page: int,
        page_size: int,
        sort: NoteSort,
    ) -> tuple[list[NoteOut], int]:
        query = self._query(filters)
        total = self.collection.count_documents(query)
        direction = 1 if sort.direction == "asc" else -1
        skip = (page - 1) * page_size
        cursor = (
            self.collection.find(query)
            .sort([(sort.field, direction), ("_id", direction)])
            .skip(skip)
            .limit(page_size)
        )
        return [self._serialize(document) for document in cursor], total

    def update(self, note_id: str, payload: NoteUpdate) -> NoteOut:
        updates = _note_update_dict(payload)
        if not updates:
            return self.get(note_id)

        updates["updated_at"] = utc_now()

        try:
            from pymongo import ReturnDocument
        except ImportError as exc:
            raise RuntimeError("pymongo is required for MongoDB updates") from exc

        document = self.collection.find_one_and_update(
            {"_id": self._object_id(note_id)},
            {"$set": updates},
            return_document=ReturnDocument.AFTER,
        )
        if document is None:
            raise NotFoundError(note_id)
        return self._serialize(document)

    def delete(self, note_id: str) -> None:
        result = self.collection.delete_one({"_id": self._object_id(note_id)})
        if result.deleted_count == 0:
            raise NotFoundError(note_id)

    def _query(self, filters: NoteFilters) -> dict[str, Any]:
        query: dict[str, Any] = {}
        if filters.q:
            query["$text"] = {"$search": filters.q}

        tags = normalize_tags(filters.tags or [])
        if tags:
            query["tags"] = {"$all": tags}

        if filters.status:
            query["status"] = filters.status

        if filters.pinned is not None:
            query["pinned"] = filters.pinned

        created_at: dict[str, datetime] = {}
        if filters.created_from:
            created_at["$gte"] = _as_utc(filters.created_from)
        if filters.created_to:
            created_at["$lte"] = _as_utc(filters.created_to)
        if created_at:
            query["created_at"] = created_at

        return query

    def _object_id(self, note_id: str) -> Any:
        try:
            from bson import ObjectId
            from bson.errors import InvalidId
        except ImportError as exc:
            raise RuntimeError("pymongo is required for MongoDB ObjectId support") from exc

        try:
            return ObjectId(note_id)
        except (InvalidId, TypeError) as exc:
            raise InvalidNoteIdError(note_id) from exc

    def _serialize(self, document: dict[str, Any]) -> NoteOut:
        note = dict(document)
        note["id"] = str(note.pop("_id"))
        return NoteOut(**note)
