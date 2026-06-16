# Mini Document Database / Searchable Notes API

A compact FastAPI service for storing, filtering, and searching note-like documents in
MongoDB Atlas. The project is intentionally small, but it includes the pieces expected in
a production-leaning backend: CRUD endpoints, schema validation, index creation, query
filters, pagination, Docker support, tests, and a short design rationale.

## Demo Video

[Watch the demo video](docs/demo-video.mp4)

The video walks through the service from setup to API usage: architecture, MongoDB Atlas
configuration, index strategy, creating notes, filtering/searching notes, updating and
deleting records, running tests, and container startup.

The video can be regenerated with:

```bash
python scripts/create_demo_video.py
```

That script is not needed to run the API. It uses Pillow and OpenCV only for generating
the MP4 asset.

## What This Project Demonstrates

- FastAPI backend with clean route, model, repository, and settings boundaries
- MongoDB Atlas-compatible PyMongo connection through `MONGODB_URI`
- CRUD operations for note documents
- Text search across `title`, `body`, and `tags`
- Query filters for `tag`, `status`, `pinned`, `created_from`, and `created_to`
- Page/page-size pagination with total-count metadata
- Startup creation of text and compound indexes
- Docker and Docker Compose support
- Deterministic API tests that do not require Atlas credentials

## Architecture

```text
Client / curl / API docs
        |
        v
FastAPI routes: app/api.py
        |
        v
Pydantic models and validation: app/models.py
        |
        v
Repository interface: app/repositories.py
        |
        +--> MongoNotesRepository -> PyMongo -> MongoDB Atlas
        |
        +--> InMemoryNotesRepository -> test suite
```

The repository interface keeps HTTP behavior separate from persistence behavior. The
production app uses `MongoNotesRepository`, while tests inject `InMemoryNotesRepository`
through FastAPI dependency overrides.

## Project Structure

```text
.
|-- app/
|   |-- api.py              # FastAPI routes and request query parsing
|   |-- db.py               # PyMongo client, collection, and index setup
|   |-- indexes.py          # Index definitions and public index manifest
|   |-- main.py             # Application factory and lifespan wiring
|   |-- models.py           # Pydantic schemas and tag normalization
|   |-- repositories.py     # Mongo and in-memory repository implementations
|   `-- settings.py         # Environment-driven settings
|-- docs/
|   `-- demo-video.mp4      # Generated walkthrough video
|-- scripts/
|   `-- create_demo_video.py
|-- tests/
|   `-- test_api.py
|-- Dockerfile
|-- docker-compose.yml
|-- pyproject.toml
|-- requirements.txt
`-- README.md
```

## Schema Design

Each note is stored as one MongoDB document:

```json
{
  "_id": "ObjectId",
  "title": "string",
  "body": "string",
  "tags": ["mongodb", "api"],
  "source": "optional string",
  "status": "active | archived",
  "pinned": false,
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

Field notes:

- `_id`: MongoDB `ObjectId`, exposed to API callers as string `id`.
- `title`: short display name, validated to 1-180 characters.
- `body`: note content, validated to 1-20,000 characters.
- `tags`: normalized to lower-case, trimmed, deduplicated strings.
- `source`: optional origin such as `meeting`, `import`, or `portfolio`.
- `status`: either `active` or `archived`.
- `pinned`: boolean for dashboard-style note pinning.
- `created_at` and `updated_at`: UTC timestamps maintained by the API.

### Schema Tradeoffs

This project embeds tags inside each note instead of creating a separate `tags`
collection. That is a good fit for small note documents because the common access pattern
is "find notes by tag" rather than "manage tag metadata". MongoDB multikey indexes make
array tag filters efficient enough for this scope.

The tradeoff is that richer tag features would need another design. If tags later require
owners, colors, aliases, descriptions, or per-tag permissions, a separate tag collection
would be cleaner.

Offset pagination with `page` and `page_size` is used because it is easy to consume and
easy to explain in a small API. For very large collections or infinite-scroll clients,
cursor pagination based on `(updated_at, _id)` would be the next upgrade.

MongoDB text indexes are used for built-in search. This keeps the project lightweight.
For relevance tuning, fuzzy matching, highlighting, or autocomplete, MongoDB Atlas Search
would be the natural next step.

## Index Strategy

Indexes are created on application startup from [app/indexes.py](app/indexes.py).

| Index | Keys | Why it exists |
| --- | --- | --- |
| `note_text_search` | `title`, `body`, `tags` as text | Keyword search without an external service |
| `status_updated_at` | `status`, `updated_at desc` | Active/archive lists sorted by recency |
| `tags_updated_at` | `tags`, `updated_at desc` | Multikey tag filters with recent-first sorting |
| `pinned_updated_at` | `pinned`, `updated_at desc` | Pinned-note dashboards |
| `created_at` | `created_at desc` | Date-range filters for imports/history views |

The public endpoint `GET /api/v1/indexes` returns the same index manifest so reviewers can
inspect the intended database access patterns without reading the code.

## Environment Variables

| Variable | Default | Purpose |
| --- | --- | --- |
| `MONGODB_URI` | `mongodb://mongo:27017` | MongoDB Atlas or local MongoDB connection URI |
| `MONGODB_DB_NAME` | `notes_api` | Database name |
| `MONGODB_COLLECTION_NAME` | `notes` | Collection name |
| `MONGODB_TIMEOUT_MS` | `5000` | PyMongo server-selection timeout |

For Atlas, use the SRV connection string from the Atlas UI:

```text
mongodb+srv://<user>:<password>@<cluster-url>/notes_api?retryWrites=true&w=majority
```

## Local Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Edit `.env` with your MongoDB Atlas URI, then run:

```bash
uvicorn app.main:app --reload
```

Open the interactive API docs:

```text
http://localhost:8000/docs
```

Health check:

```bash
curl http://localhost:8000/health
```

Expected response:

```json
{"status":"ok"}
```

## Docker

For a credential-free local demo, Docker Compose starts both the API and a local MongoDB
container:

```bash
docker compose up --build
```

For Atlas-backed usage, set `MONGODB_URI` in `.env` and run:

```bash
docker compose up --build api
```

The API listens on:

```text
http://localhost:8000
```

## API Reference

Base path: `/api/v1`

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Health check |
| `GET` | `/api/v1/indexes` | Index manifest and rationale |
| `POST` | `/api/v1/notes` | Create a note |
| `GET` | `/api/v1/notes` | List notes with filters and pagination |
| `GET` | `/api/v1/notes/{id}` | Fetch one note |
| `PATCH` | `/api/v1/notes/{id}` | Update one note |
| `DELETE` | `/api/v1/notes/{id}` | Delete one note |

### Create a Note

```bash
curl -X POST http://localhost:8000/api/v1/notes ^
  -H "Content-Type: application/json" ^
  -d "{\"title\":\"MongoDB Atlas Notes\",\"body\":\"Store searchable API notes.\",\"tags\":[\"MongoDB\",\"api\",\"mongodb\"],\"source\":\"portfolio\",\"pinned\":true}"
```

The API trims strings and normalizes tags, so the duplicate `mongodb` tag is removed and
tags are returned in lower case:

```json
{
  "title": "MongoDB Atlas Notes",
  "body": "Store searchable API notes.",
  "tags": ["mongodb", "api"],
  "source": "portfolio",
  "status": "active",
  "pinned": true,
  "id": "665f...",
  "created_at": "2026-06-16T12:00:00Z",
  "updated_at": "2026-06-16T12:00:00Z"
}
```

### Search, Filter, and Paginate

```bash
curl "http://localhost:8000/api/v1/notes?q=text%20index&tag=mongodb&status=active&pinned=true&page=1&page_size=10"
```

Supported query parameters:

| Parameter | Example | Behavior |
| --- | --- | --- |
| `q` | `q=text index` | MongoDB `$text` search over title, body, and tags |
| `tag` | `tag=mongodb&tag=api` | Requires all provided tags using `$all` |
| `status` | `status=active` | Filters active or archived notes |
| `pinned` | `pinned=true` | Filters pinned or unpinned notes |
| `created_from` | `created_from=2026-01-01T00:00:00Z` | Inclusive lower creation-date bound |
| `created_to` | `created_to=2026-12-31T23:59:59Z` | Inclusive upper creation-date bound |
| `page` | `page=2` | One-based page number |
| `page_size` | `page_size=25` | Page size, capped at 100 |
| `sort_by` | `sort_by=updated_at` | One of `updated_at`, `created_at`, or `title` |
| `sort_order` | `sort_order=desc` | `asc` or `desc` |

Example response shape:

```json
{
  "items": [
    {
      "id": "665f...",
      "title": "Pinned search recipe",
      "body": "Mongo text index examples",
      "tags": ["mongodb"],
      "source": null,
      "status": "active",
      "pinned": true,
      "created_at": "2026-06-16T12:00:00Z",
      "updated_at": "2026-06-16T12:00:00Z"
    }
  ],
  "meta": {
    "page": 1,
    "page_size": 10,
    "total": 1,
    "pages": 1
  }
}
```

### Update a Note

```bash
curl -X PATCH http://localhost:8000/api/v1/notes/<id> ^
  -H "Content-Type: application/json" ^
  -d "{\"status\":\"archived\",\"pinned\":false}"
```

Only provided fields are changed. `updated_at` is refreshed when the payload contains a
real update.

### Delete a Note

```bash
curl -X DELETE http://localhost:8000/api/v1/notes/<id>
```

Successful deletes return `204 No Content`.

## Tests

```bash
pytest
```

The tests cover:

- create and fetch behavior
- tag normalization and duplicate removal
- filters and pagination metadata
- text-search behavior through the in-memory test repository
- update and delete behavior
- validation errors
- public index manifest

The test suite injects an in-memory repository. This keeps tests fast and deterministic
while the production app still uses PyMongo against MongoDB Atlas.

## Troubleshooting

If Atlas connection fails, check that:

- the Atlas database user and password are correct
- the Atlas network access list includes your IP address
- `MONGODB_URI` includes the target database name
- `dnspython` is installed for `mongodb+srv://` connection strings

If Docker Compose starts the API before MongoDB is ready, rerun:

```bash
docker compose up api
```

PyMongo retries server selection during the configured timeout, but first startup on a
fresh MongoDB container can still take a few seconds.
