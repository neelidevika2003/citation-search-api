"""A local FastAPI service for source-linked paragraph retrieval."""
import hashlib
import re
import sqlite3
from contextlib import closing, asynccontextmanager
from fastapi import Path
from typing import Annotated

from fastapi import FastAPI, Query
from pydantic import BaseModel, Field, field_validator


class Document(BaseModel):
    title: str = Field(min_length=1, max_length=180)
    body: str = Field(min_length=1, max_length=120_000)

    @field_validator("title", "body")
    @classmethod
    def reject_blank(cls, value):
        if not value.strip():
            raise ValueError("Expected non-empty text")
        return value.strip()


def create_app(path="citations.sqlite3"):
    def connect():
        return sqlite3.connect(path, timeout=10)

    @asynccontextmanager
    async def lifespan(app):
        with closing(connect()) as db, db:
            db.execute("""CREATE VIRTUAL TABLE IF NOT EXISTS passages USING fts5(
                document_id UNINDEXED, paragraph UNINDEXED, title, body, tokenize='porter unicode61')""")
        yield

    api = FastAPI(title="Citation Search", version="1.0", lifespan=lifespan)

    @api.put("/documents/{document_id}")
    def index(document_id: Annotated[str, Path(pattern=r"^[a-z0-9-]{1,64}$")], document: Document):
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", document.body) if p.strip()]
        with closing(connect()) as db, db:
            db.execute("DELETE FROM passages WHERE document_id=?", (document_id,))
            db.executemany("INSERT INTO passages VALUES (?, ?, ?, ?)", [
                (document_id, i, document.title, p) for i, p in enumerate(paragraphs, 1)
            ])
        return {"document_id": document_id, "paragraphs": len(paragraphs)}

    @api.get("/search")
    def search(q: Annotated[str, Query(min_length=1, max_length=300)], limit: Annotated[int, Query(ge=1, le=20)] = 5):
        terms = list(dict.fromkeys(re.findall(r"[^\W_]+", q.casefold())))
        if not terms:
            return {"hits": []}
        expression = " OR ".join(f'"{term}"' for term in terms)
        with closing(connect()) as db:
            rows = db.execute("""SELECT document_id, paragraph, title, body FROM passages
                WHERE passages MATCH ? ORDER BY bm25(passages,0,0,0.7,1), document_id, paragraph
                LIMIT ?""", (expression, limit)).fetchall()
        hits = []
        for key, paragraph, title, body in rows:
            digest = hashlib.sha256(body.encode()).hexdigest()[:12]
            hits.append({"citation": f"{key}#p{paragraph}@{digest}", "title": title, "excerpt": body})
        return {"hits": hits}

    return api


app = create_app()
