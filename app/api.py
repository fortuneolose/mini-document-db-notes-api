from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.indexes import INDEX_MANIFEST
from app.models import NoteCreate, NoteOut, NotePage, NoteUpdate, PageMeta
from app.repositories import (
    InvalidNoteIdError,
    NoteFilters,
    NotesRepository,
    NoteSort,
    NotFoundError,
)


router = APIRouter(prefix="/api/v1")


def get_repository() -> NotesRepository:
    raise RuntimeError("Repository dependency was not configured")


def _not_found(note_id: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Note {note_id} was not found",
    )


def _bad_id(note_id: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=f"Invalid note id: {note_id}",
    )


@router.get("/indexes")
def get_indexes() -> dict[str, list[dict[str, object]]]:
    return {"indexes": INDEX_MANIFEST}


@router.post("/notes", response_model=NoteOut, status_code=status.HTTP_201_CREATED)
def create_note(
    payload: NoteCreate,
    repository: Annotated[NotesRepository, Depends(get_repository)],
) -> NoteOut:
    return repository.create(payload)


@router.get("/notes", response_model=NotePage)
def list_notes(
    repository: Annotated[NotesRepository, Depends(get_repository)],
    q: Annotated[str | None, Query(min_length=1, max_length=200)] = None,
    tag: Annotated[list[str] | None, Query(alias="tag")] = None,
    status_filter: Annotated[Literal["active", "archived"] | None, Query(alias="status")] = None,
    pinned: bool | None = None,
    created_from: datetime | None = None,
    created_to: datetime | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    sort_by: Literal["updated_at", "created_at", "title"] = "updated_at",
    sort_order: Literal["asc", "desc"] = "desc",
) -> NotePage:
    filters = NoteFilters(
        q=q,
        tags=tag or [],
        status=status_filter,
        pinned=pinned,
        created_from=created_from,
        created_to=created_to,
    )
    sort = NoteSort(field=sort_by, direction=sort_order)
    items, total = repository.list(filters=filters, page=page, page_size=page_size, sort=sort)
    pages = (total + page_size - 1) // page_size
    return NotePage(
        items=items,
        meta=PageMeta(page=page, page_size=page_size, total=total, pages=pages),
    )


@router.get("/notes/{note_id}", response_model=NoteOut)
def get_note(
    note_id: str,
    repository: Annotated[NotesRepository, Depends(get_repository)],
) -> NoteOut:
    try:
        return repository.get(note_id)
    except InvalidNoteIdError as exc:
        raise _bad_id(note_id) from exc
    except NotFoundError as exc:
        raise _not_found(note_id) from exc


@router.patch("/notes/{note_id}", response_model=NoteOut)
def update_note(
    note_id: str,
    payload: NoteUpdate,
    repository: Annotated[NotesRepository, Depends(get_repository)],
) -> NoteOut:
    try:
        return repository.update(note_id, payload)
    except InvalidNoteIdError as exc:
        raise _bad_id(note_id) from exc
    except NotFoundError as exc:
        raise _not_found(note_id) from exc


@router.delete("/notes/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(
    note_id: str,
    repository: Annotated[NotesRepository, Depends(get_repository)],
) -> Response:
    try:
        repository.delete(note_id)
    except InvalidNoteIdError as exc:
        raise _bad_id(note_id) from exc
    except NotFoundError as exc:
        raise _not_found(note_id) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
