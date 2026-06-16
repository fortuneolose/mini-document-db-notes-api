from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import create_app
from app.repositories import InMemoryNotesRepository


def build_client() -> TestClient:
    return TestClient(create_app(repository=InMemoryNotesRepository()))


def test_create_and_get_note() -> None:
    client = build_client()

    response = client.post(
        "/api/v1/notes",
        json={
            "title": " MongoDB Atlas Notes ",
            "body": "Store searchable API notes.",
            "tags": ["MongoDB", "api", "mongodb"],
            "source": "portfolio",
            "pinned": True,
        },
    )

    assert response.status_code == 201
    created = response.json()
    assert created["title"] == "MongoDB Atlas Notes"
    assert created["tags"] == ["mongodb", "api"]
    assert created["status"] == "active"
    assert created["pinned"] is True

    fetched = client.get(f"/api/v1/notes/{created['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["id"] == created["id"]


def test_list_notes_filters_and_pagination() -> None:
    client = build_client()
    notes = [
        {
            "title": "FastAPI MongoDB",
            "body": "Build CRUD endpoints",
            "tags": ["python", "api"],
            "pinned": True,
        },
        {
            "title": "Atlas indexing",
            "body": "Text search and compound indexes",
            "tags": ["mongodb", "api"],
        },
        {
            "title": "Archived import",
            "body": "Old migrated note",
            "tags": ["mongodb"],
            "status": "archived",
        },
    ]
    for note in notes:
        assert client.post("/api/v1/notes", json=note).status_code == 201

    response = client.get(
        "/api/v1/notes?tag=api&status=active&created_from=2000-01-01T00:00:00"
        "&page=1&page_size=1"
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["meta"] == {"page": 1, "page_size": 1, "total": 2, "pages": 2}
    assert len(payload["items"]) == 1
    assert "api" in payload["items"][0]["tags"]


def test_text_search_and_boolean_filter() -> None:
    client = build_client()
    client.post(
        "/api/v1/notes",
        json={
            "title": "Pinned search recipe",
            "body": "Mongo text index examples",
            "tags": ["mongodb"],
            "pinned": True,
        },
    )
    client.post(
        "/api/v1/notes",
        json={"title": "Unpinned task", "body": "Pagination notes", "tags": ["api"]},
    )

    response = client.get("/api/v1/notes?q=text%20index&pinned=true")

    assert response.status_code == 200
    payload = response.json()
    assert payload["meta"]["total"] == 1
    assert payload["items"][0]["title"] == "Pinned search recipe"


def test_update_and_delete_note() -> None:
    client = build_client()
    created = client.post(
        "/api/v1/notes",
        json={"title": "Draft", "body": "Needs tags", "tags": []},
    ).json()

    patched = client.patch(
        f"/api/v1/notes/{created['id']}",
        json={"title": "Final", "tags": ["Search", "API"]},
    )
    assert patched.status_code == 200
    assert patched.json()["title"] == "Final"
    assert patched.json()["tags"] == ["search", "api"]

    deleted = client.delete(f"/api/v1/notes/{created['id']}")
    assert deleted.status_code == 204

    missing = client.get(f"/api/v1/notes/{created['id']}")
    assert missing.status_code == 404


def test_validation_and_index_manifest() -> None:
    client = build_client()

    assert client.get("/health").json() == {"status": "ok"}

    invalid = client.post("/api/v1/notes", json={"title": "", "body": ""})
    assert invalid.status_code == 422

    indexes = client.get("/api/v1/indexes")
    assert indexes.status_code == 200
    names = {index["name"] for index in indexes.json()["indexes"]}
    assert {"note_text_search", "status_updated_at", "tags_updated_at"}.issubset(names)
