from __future__ import annotations

from pathlib import Path
from textwrap import wrap

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "demo-video.mp4"

WIDTH = 1280
HEIGHT = 720
FPS = 24

BG = "#f7f8fb"
INK = "#18202f"
MUTED = "#586174"
PANEL = "#ffffff"
BORDER = "#d7dce8"
BLUE = "#2563eb"
GREEN = "#0f8f5f"
AMBER = "#b7791f"
RED = "#b42318"
CODE_BG = "#101827"
CODE_TEXT = "#e7edf7"


def font(size: int, bold: bool = False, mono: bool = False) -> ImageFont.FreeTypeFont:
    candidates: list[Path]
    if mono:
        candidates = [
            Path("C:/Windows/Fonts/consolab.ttf" if bold else "C:/Windows/Fonts/consola.ttf"),
            Path("C:/Windows/Fonts/courbd.ttf" if bold else "C:/Windows/Fonts/cour.ttf"),
        ]
    else:
        candidates = [
            Path("C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf"),
            Path("C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf"),
        ]

    for candidate in candidates:
        if candidate.exists():
            return ImageFont.truetype(str(candidate), size=size)
    return ImageFont.load_default()


TITLE = font(48, bold=True)
SUBTITLE = font(26)
H2 = font(32, bold=True)
BODY = font(24)
SMALL = font(18)
TINY = font(15)
CODE = font(19, mono=True)
CODE_BOLD = font(19, bold=True, mono=True)


def rounded(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], fill: str, outline: str = BORDER) -> None:
    draw.rounded_rectangle(box, radius=12, fill=fill, outline=outline, width=2)


def text(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    value: str,
    fill: str = INK,
    font_obj: ImageFont.ImageFont = BODY,
) -> None:
    draw.text(xy, value, fill=fill, font=font_obj)


def wrapped_text(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    value: str,
    max_chars: int,
    fill: str = INK,
    font_obj: ImageFont.ImageFont = BODY,
    line_gap: int = 8,
) -> int:
    x, y = xy
    for line in wrap(value, width=max_chars):
        draw.text((x, y), line, fill=fill, font=font_obj)
        y += font_obj.size + line_gap
    return y


def bullet_list(draw: ImageDraw.ImageDraw, xy: tuple[int, int], items: list[str], max_chars: int = 64) -> int:
    x, y = xy
    for item in items:
        draw.ellipse((x, y + 10, x + 9, y + 19), fill=BLUE)
        y = wrapped_text(draw, (x + 24, y), item, max_chars=max_chars, font_obj=BODY)
        y += 8
    return y


def code_block(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], lines: list[str]) -> None:
    rounded(draw, box, CODE_BG, outline="#27334a")
    x, y = box[0] + 24, box[1] + 22
    for line in lines:
        color = CODE_TEXT
        font_obj = CODE
        if line.startswith("#"):
            color = "#8da2c7"
        if line.startswith(("POST", "GET", "PATCH", "DELETE", "204", "201", "200")):
            color = "#93c5fd"
            font_obj = CODE_BOLD
        draw.text((x, y), line, fill=color, font=font_obj)
        y += 27


def base_frame(title_value: str, subtitle: str | None = None) -> Image.Image:
    image = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, WIDTH, 88), fill="#eef3ff")
    draw.rectangle((0, 86, WIDTH, 88), fill="#dbe6ff")
    text(draw, (52, 22), title_value, fill=INK, font_obj=H2)
    if subtitle:
        text(draw, (52, 58), subtitle, fill=MUTED, font_obj=SMALL)
    text(draw, (1050, 34), "FastAPI + MongoDB", fill=BLUE, font_obj=SMALL)
    return image


def intro(progress: float) -> Image.Image:
    image = Image.new("RGB", (WIDTH, HEIGHT), "#111827")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, WIDTH, HEIGHT), fill="#111827")
    draw.rectangle((0, 0, int(WIDTH * progress), 8), fill=BLUE)
    draw.rounded_rectangle((80, 118, 1200, 602), radius=18, fill="#f8fafc")
    text(draw, (130, 168), "Mini Document Database", fill=INK, font_obj=TITLE)
    text(draw, (130, 224), "Searchable Notes API", fill=BLUE, font_obj=TITLE)
    wrapped_text(
        draw,
        (130, 306),
        "A small backend project showing MongoDB Atlas CRUD, text indexes, query filters, pagination, Docker, and tests.",
        max_chars=76,
        fill=MUTED,
        font_obj=SUBTITLE,
        line_gap=10,
    )
    code_block(
        draw,
        (130, 420, 1148, 552),
        [
            "GET    /health",
            "POST   /api/v1/notes",
            "GET    /api/v1/notes?q=mongo&tag=api&page=1",
            "PATCH  /api/v1/notes/{id}",
            "DELETE /api/v1/notes/{id}",
        ],
    )
    return image


def architecture(progress: float) -> Image.Image:
    image = base_frame("Application Operation", "Request flow and dependency boundaries")
    draw = ImageDraw.Draw(image)

    labels = [
        ("Client / curl / Swagger UI", "sends JSON requests"),
        ("FastAPI routes", "parse HTTP + query params"),
        ("Pydantic models", "validate payloads and normalize tags"),
        ("Repository interface", "separates API from persistence"),
        ("PyMongo collection", "runs CRUD queries and filters"),
        ("MongoDB Atlas", "stores indexed note documents"),
    ]

    x_positions = [60, 255, 450, 645, 840, 1035]
    visible = min(len(labels), max(1, int(progress * (len(labels) + 1))))
    for index, (heading, caption) in enumerate(labels):
        x = x_positions[index]
        y = 210
        fill = PANEL if index < visible else "#eef1f6"
        rounded(draw, (x, y, x + 165, y + 170), fill)
        text(draw, (x + 16, y + 28), heading, fill=INK if index < visible else MUTED, font_obj=SMALL)
        wrapped_text(
            draw,
            (x + 16, y + 76),
            caption,
            max_chars=16,
            fill=MUTED,
            font_obj=TINY,
            line_gap=4,
        )
        if index < len(labels) - 1:
            arrow_color = BLUE if index + 1 < visible else BORDER
            draw.line((x + 170, y + 84, x + 190, y + 84), fill=arrow_color, width=4)
            draw.polygon(
                [(x + 190, y + 84), (x + 180, y + 76), (x + 180, y + 92)],
                fill=arrow_color,
            )

    rounded(draw, (120, 465, 1160, 610), "#ffffff")
    bullet_list(
        draw,
        (150, 496),
        [
            "Production wiring uses MongoNotesRepository and PyMongo.",
            "Tests inject InMemoryNotesRepository through FastAPI dependency overrides.",
            "The route layer stays focused on HTTP behavior, not database details.",
        ],
        max_chars=88,
    )
    return image


def setup_screen(progress: float) -> Image.Image:
    image = base_frame("Setup Paths", "Atlas-backed service or local Docker demo")
    draw = ImageDraw.Draw(image)
    rounded(draw, (70, 130, 605, 610), PANEL)
    rounded(draw, (675, 130, 1210, 610), PANEL)
    text(draw, (105, 170), "MongoDB Atlas", fill=BLUE, font_obj=H2)
    bullet_list(
        draw,
        (105, 228),
        [
            "Create a cluster and database user.",
            "Allow your IP address in Network Access.",
            "Copy the mongodb+srv connection string.",
            "Set MONGODB_URI in .env.",
        ],
        max_chars=40,
    )
    code_block(
        draw,
        (105, 430, 570, 555),
        [
            "MONGODB_URI=mongodb+srv://...",
            "MONGODB_DB_NAME=notes_api",
            "MONGODB_COLLECTION_NAME=notes",
        ],
    )

    text(draw, (710, 170), "Local Docker", fill=GREEN, font_obj=H2)
    bullet_list(
        draw,
        (710, 228),
        [
            "Compose starts the API and MongoDB.",
            "Default URI points to mongodb://mongo:27017.",
            "No Atlas credentials needed for local exploration.",
        ],
        max_chars=40,
    )
    code_block(
        draw,
        (710, 430, 1175, 555),
        [
            "docker compose up --build",
            "",
            "# API",
            "http://localhost:8000/docs",
        ],
    )
    draw.rectangle((70, 650, 70 + int(1140 * progress), 660), fill=BLUE)
    return image


def indexes_screen(progress: float) -> Image.Image:
    image = base_frame("Indexes", "Created on startup from app/indexes.py")
    draw = ImageDraw.Draw(image)
    rows = [
        ("note_text_search", "title/body/tags text", "Keyword search"),
        ("status_updated_at", "status + updated_at", "Active/archive lists"),
        ("tags_updated_at", "tags + updated_at", "Multikey tag filters"),
        ("pinned_updated_at", "pinned + updated_at", "Pinned dashboards"),
        ("created_at", "created_at desc", "Date range filters"),
    ]
    rounded(draw, (74, 138, 1206, 610), PANEL)
    text(draw, (112, 174), "Index", fill=MUTED, font_obj=SMALL)
    text(draw, (440, 174), "Keys", fill=MUTED, font_obj=SMALL)
    text(draw, (820, 174), "Query Pattern", fill=MUTED, font_obj=SMALL)
    y = 222
    visible = min(len(rows), max(1, int(progress * (len(rows) + 1))))
    for idx, (name, keys, reason) in enumerate(rows):
        row_fill = "#eef6ff" if idx < visible else "#f4f6fa"
        draw.rounded_rectangle((104, y - 12, 1176, y + 52), radius=8, fill=row_fill)
        text(draw, (124, y), name, fill=BLUE if idx < visible else MUTED, font_obj=BODY)
        text(draw, (440, y), keys, fill=INK if idx < visible else MUTED, font_obj=BODY)
        text(draw, (820, y), reason, fill=INK if idx < visible else MUTED, font_obj=BODY)
        y += 76
    code_block(
        draw,
        (104, 535, 1176, 590),
        ["GET /api/v1/indexes  -> public manifest with rationale"],
    )
    return image


def create_note_screen(progress: float) -> Image.Image:
    image = base_frame("Create Note", "POST /api/v1/notes")
    draw = ImageDraw.Draw(image)
    code_block(
        draw,
        (60, 132, 610, 618),
        [
            "POST /api/v1/notes",
            "Content-Type: application/json",
            "",
            "{",
            '  "title": " MongoDB Atlas Notes ",',
            '  "body": "Store searchable API notes.",',
            '  "tags": ["MongoDB", "api", "mongodb"],',
            '  "source": "portfolio",',
            '  "pinned": true',
            "}",
        ],
    )
    response_lines = [
        "201 Created",
        "{",
        '  "id": "665f...",',
        '  "title": "MongoDB Atlas Notes",',
        '  "tags": ["mongodb", "api"],',
        '  "status": "active",',
        '  "pinned": true,',
        '  "created_at": "2026-06-16T12:00:00Z",',
        '  "updated_at": "2026-06-16T12:00:00Z"',
        "}",
    ]
    code_block(draw, (670, 132, 1220, 618), response_lines[: max(1, int(progress * len(response_lines)))])
    return image


def search_screen(progress: float) -> Image.Image:
    image = base_frame("Search, Filters, Pagination", "GET /api/v1/notes")
    draw = ImageDraw.Draw(image)
    code_block(
        draw,
        (72, 132, 1208, 275),
        [
            "GET /api/v1/notes?q=text%20index&tag=mongodb&status=active",
            "    &pinned=true&page=1&page_size=10&sort_by=updated_at",
        ],
    )
    cards = [
        ("q", "MongoDB text search over title, body, tags"),
        ("tag", "Requires all provided tags with $all"),
        ("status", "Narrows active or archived notes"),
        ("pinned", "Supports dashboard-style pinned views"),
        ("page/page_size", "Returns items plus total and pages"),
        ("sort", "updated_at, created_at, or title"),
    ]
    x, y = 92, 330
    for idx, (label, detail) in enumerate(cards):
        visible = progress > idx / len(cards)
        fill = "#ffffff" if visible else "#eef1f6"
        rounded(draw, (x, y, x + 335, y + 105), fill)
        text(draw, (x + 22, y + 18), label, fill=BLUE if visible else MUTED, font_obj=H2)
        wrapped_text(draw, (x + 22, y + 60), detail, max_chars=28, fill=MUTED, font_obj=SMALL, line_gap=2)
        x += 370
        if x > 900:
            x = 92
            y += 130
    return image


def update_delete_screen(progress: float) -> Image.Image:
    image = base_frame("Update and Delete", "PATCH changes only provided fields; DELETE returns 204")
    draw = ImageDraw.Draw(image)
    code_block(
        draw,
        (70, 130, 605, 610),
        [
            "PATCH /api/v1/notes/{id}",
            "Content-Type: application/json",
            "",
            "{",
            '  "status": "archived",',
            '  "pinned": false',
            "}",
            "",
            "200 OK",
            'updated_at -> refreshed',
        ],
    )
    code_block(
        draw,
        (675, 130, 1210, 610),
        [
            "DELETE /api/v1/notes/{id}",
            "",
            "204 No Content",
            "",
            "# Follow-up fetch",
            "GET /api/v1/notes/{id}",
            "",
            "404 Not Found",
        ],
    )
    draw.rectangle((70, 646, 70 + int(1140 * progress), 658), fill=RED)
    return image


def tests_screen(progress: float) -> Image.Image:
    image = base_frame("Test Suite", "Fast, deterministic API coverage")
    draw = ImageDraw.Draw(image)
    code_block(
        draw,
        (72, 132, 1208, 310),
        [
            "pytest -q",
            ".....",
            "5 passed",
        ],
    )
    bullet_list(
        draw,
        (100, 360),
        [
            "Tests use FastAPI TestClient against create_app(repository=InMemoryNotesRepository()).",
            "No Atlas credentials are needed for CI or local verification.",
            "Coverage includes create/get, filters, pagination, search, update, delete, validation, and index manifest.",
        ],
        max_chars=90,
    )
    rounded(draw, (910, 430, 1160, 560), "#ecfdf3", outline="#b7e4c7")
    text(draw, (950, 462), "Repository swap", fill=GREEN, font_obj=H2)
    text(draw, (950, 510), "same routes, test storage", fill=MUTED, font_obj=SMALL)
    return image


def closing(progress: float) -> Image.Image:
    image = Image.new("RGB", (WIDTH, HEIGHT), "#0f172a")
    draw = ImageDraw.Draw(image)
    text(draw, (90, 102), "What reviewers should see", fill="#ffffff", font_obj=TITLE)
    bullet_list(
        draw,
        (115, 205),
        [
            "MongoDB-oriented data model with explicit tradeoffs.",
            "Indexes mapped to real query patterns.",
            "Working API surface with validation and pagination.",
            "Tests isolated from external infrastructure.",
            "Docker path for local demo and Atlas path for hosted data.",
        ],
        max_chars=78,
    )
    code_block(
        draw,
        (115, 520, 1165, 630),
        [
            "Repository: github.com/fortuneolose/mini-document-db-notes-api",
            "Demo asset: docs/demo-video.mp4",
        ],
    )
    draw.rectangle((0, HEIGHT - 8, int(WIDTH * progress), HEIGHT), fill=BLUE)
    return image


SCENES = [
    (intro, 5.0),
    (architecture, 8.0),
    (setup_screen, 8.0),
    (indexes_screen, 8.0),
    (create_note_screen, 9.0),
    (search_screen, 9.0),
    (update_delete_screen, 7.0),
    (tests_screen, 7.0),
    (closing, 6.0),
]


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(OUTPUT), fourcc, FPS, (WIDTH, HEIGHT))
    if not writer.isOpened():
        raise RuntimeError(f"Could not open video writer for {OUTPUT}")

    try:
        for scene, seconds in SCENES:
            frames = int(seconds * FPS)
            for frame_index in range(frames):
                progress = frame_index / max(frames - 1, 1)
                pil_frame = scene(progress)
                bgr = cv2.cvtColor(np.array(pil_frame), cv2.COLOR_RGB2BGR)
                writer.write(bgr)
    finally:
        writer.release()

    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()
