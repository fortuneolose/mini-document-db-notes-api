from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


NoteStatus = Literal["active", "archived"]


def normalize_tags(tags: list[str]) -> list[str]:
    normalized: list[str] = []
    seen: set[str] = set()
    for tag in tags:
        value = " ".join(tag.strip().lower().split())
        if value and value not in seen:
            normalized.append(value)
            seen.add(value)
    return normalized


class NoteBase(BaseModel):
    title: str = Field(min_length=1, max_length=180)
    body: str = Field(min_length=1, max_length=20_000)
    tags: list[str] = Field(default_factory=list, max_length=20)
    source: str | None = Field(default=None, max_length=300)
    status: NoteStatus = "active"
    pinned: bool = False

    @field_validator("title", "body", "source")
    @classmethod
    def trim_text(cls, value: str | None) -> str | None:
        if value is None:
            return value
        return value.strip()

    @field_validator("tags")
    @classmethod
    def clean_tags(cls, value: list[str]) -> list[str]:
        return normalize_tags(value)


class NoteCreate(NoteBase):
    pass


class NoteUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=180)
    body: str | None = Field(default=None, min_length=1, max_length=20_000)
    tags: list[str] | None = Field(default=None, max_length=20)
    source: str | None = Field(default=None, max_length=300)
    status: NoteStatus | None = None
    pinned: bool | None = None

    @field_validator("title", "body", "source")
    @classmethod
    def trim_text(cls, value: str | None) -> str | None:
        if value is None:
            return value
        return value.strip()

    @field_validator("tags")
    @classmethod
    def clean_tags(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return value
        return normalize_tags(value)


class NoteOut(NoteBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    created_at: datetime
    updated_at: datetime


class PageMeta(BaseModel):
    page: int
    page_size: int
    total: int
    pages: int


class NotePage(BaseModel):
    items: list[NoteOut]
    meta: PageMeta
