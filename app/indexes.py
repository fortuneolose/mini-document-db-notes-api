from __future__ import annotations

INDEX_SPECS = [
    {
        "keys": [("title", "text"), ("body", "text"), ("tags", "text")],
        "options": {"name": "note_text_search", "default_language": "english"},
    },
    {
        "keys": [("status", 1), ("updated_at", -1)],
        "options": {"name": "status_updated_at"},
    },
    {
        "keys": [("tags", 1), ("updated_at", -1)],
        "options": {"name": "tags_updated_at"},
    },
    {
        "keys": [("pinned", 1), ("updated_at", -1)],
        "options": {"name": "pinned_updated_at"},
    },
    {
        "keys": [("created_at", -1)],
        "options": {"name": "created_at"},
    },
]

INDEX_MANIFEST = [
    {
        "name": "note_text_search",
        "keys": {"title": "text", "body": "text", "tags": "text"},
        "reason": "Supports keyword search without an external search service.",
    },
    {
        "name": "status_updated_at",
        "keys": {"status": 1, "updated_at": -1},
        "reason": "Optimizes common active/archive lists sorted by recency.",
    },
    {
        "name": "tags_updated_at",
        "keys": {"tags": 1, "updated_at": -1},
        "reason": "Uses MongoDB multikey indexing for tag filters and recent-tag views.",
    },
    {
        "name": "pinned_updated_at",
        "keys": {"pinned": 1, "updated_at": -1},
        "reason": "Keeps pinned-note dashboard queries narrow and sorted.",
    },
    {
        "name": "created_at",
        "keys": {"created_at": -1},
        "reason": "Supports creation-date range filters for imports and history views.",
    },
]
