# Demo Video Script

This is the narration/storyboard used by `scripts/create_demo_video.py`.

1. Introduce the Mini Document Database / Searchable Notes API.
2. Show the architecture: FastAPI routes, Pydantic models, repository layer, PyMongo, and MongoDB Atlas.
3. Explain environment configuration through `MONGODB_URI`, database name, and collection name.
4. Show startup index creation for text search, status, tags, pinned notes, and creation dates.
5. Create a note and show tag normalization, duplicate removal, timestamps, and generated id.
6. Search and filter notes using `q`, `tag`, `status`, `pinned`, `page`, and `page_size`.
7. Update a note with `PATCH` and explain partial update behavior.
8. Delete a note and show the `204 No Content` response.
9. Run the test suite and explain the in-memory repository used for deterministic tests.
10. Show Docker and MongoDB Atlas run paths.
11. Close with the schema/index tradeoffs and suggested future upgrades.
