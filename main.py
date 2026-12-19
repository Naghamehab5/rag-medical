"""FastAPI service: POST /ask {"question": "..."} -> answer plus citations."""

from __future__ import annotations

import time

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

import config
from answer import answer as build_answer
from answer import citations
from retriever import Index, get_index


class AskRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=500)
    top_k: int = Field(default=config.TOP_K, ge=1, le=10)


def create_app(index: Index | None = None) -> FastAPI:
    app = FastAPI(title="Medical RAG service", version="1.0.0")
    app.state.index = index

    def current_index() -> Index:
        if app.state.index is None:
            app.state.index = get_index()
        return app.state.index

    @app.get("/health")
    def health() -> dict:
        idx = current_index()
        return {
            "status": "ok",
            "backend": idx.backend_name,
            "chunks": len(idx.chunks),
            "documents": len({chunk.doc_id for chunk in idx.chunks}),
        }

    @app.post("/ask")
    def ask(request: AskRequest) -> dict:
        started = time.perf_counter()
        try:
            idx = current_index()
        except (FileNotFoundError, RuntimeError) as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        hits = idx.search(request.question, top_k=request.top_k)
        text, mode = build_answer(request.question, hits)
        return {
            "question": request.question,
            "answer": text,
            "mode": mode,
            "citations": citations(hits),
            "latency_ms": round((time.perf_counter() - started) * 1000, 1),
        }

    return app


app = create_app()
