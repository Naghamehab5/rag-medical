"""FastAPI service: GET / demo page, POST /ask {"question": "..."} -> answer plus citations."""

from __future__ import annotations

import time

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

import config
from answer import answer as build_answer
from answer import citations
from retriever import Index, get_index


class AskRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=500)
    top_k: int = Field(default=config.TOP_K, ge=1, le=10)


INDEX_HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Medical RAG - answers with sources</title>
<style>
  * { box-sizing: border-box; }
  body {
    margin: 0; min-height: 100vh;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    background: #ffffff; color: #111827;
    display: flex; justify-content: center; padding: 48px 20px;
  }
  main { width: 100%; max-width: 760px; }
  h1 { font-size: 28px; margin: 0 0 6px; letter-spacing: -0.02em; }
  .sub { color: #475569; margin: 0 0 28px; font-size: 15px; line-height: 1.55; }
  form { display: flex; gap: 10px; }
  input[type=text] {
    flex: 1; padding: 14px 16px; font-size: 16px; border-radius: 10px;
    border: 1px solid #d1d5db; background: #ffffff; color: #111827; outline: none;
  }
  input[type=text]:focus { border-color: #2563eb; }
  button {
    padding: 14px 26px; font-size: 16px; font-weight: 600; border: 0;
    border-radius: 10px; cursor: pointer; background: #2563eb; color: #fff;
  }
  button:disabled { opacity: .6; cursor: default; }
  .chips { margin: 14px 0 0; display: flex; flex-wrap: wrap; gap: 8px; }
  .chip {
    font-size: 13px; padding: 7px 12px; border-radius: 999px; background: #f9fafb;
    border: 1px solid #d1d5db; color: #334155; cursor: pointer;
  }
  .chip:hover { border-color: #2563eb; color: #1d4ed8; }
  #out { margin-top: 32px; }
  .card { background: #f9fafb; border: 1px solid #d1d5db; border-radius: 12px; padding: 20px 22px; margin-bottom: 16px; }
  .label { font-size: 12px; text-transform: uppercase; letter-spacing: .08em; color: #2563eb; margin: 0 0 10px; }
  .answer { font-size: 16px; line-height: 1.65; margin: 0; white-space: pre-wrap; }
  .meta { color: #6b7280; font-size: 13px; margin: 12px 0 0; }
  .sources { margin: 0; padding: 0; list-style: none; }
  .sources li { padding: 9px 0; border-bottom: 1px solid #e5e7eb; font-size: 14px; line-height: 1.5; }
  .sources li:last-child { border-bottom: 0; }
  .sources a { color: #1d4ed8; text-decoration: none; word-break: break-all; }
  .sources a:hover { text-decoration: underline; }
  .err { color: #b91c1c; }
  footer { margin-top: 40px; color: #6b7280; font-size: 13px; line-height: 1.6; }
  footer a { color: #1d4ed8; text-decoration: none; }
</style>
</head>
<body>
<main>
  <h1>Medical RAG</h1>
  <p class="sub">Ask a health question. The answer is put together only from WHO fact sheets, and every answer lists the fact sheets it came from.</p>
  <form id="f">
    <input id="q" type="text" placeholder="e.g. What are the symptoms of dengue?" autocomplete="off" maxlength="500">
    <button id="b" type="submit">Ask</button>
  </form>
  <div class="chips" id="chips"></div>
  <div id="out"></div>
  <footer>Built by Nagham Ehab &middot; <a href="https://github.com/Naghamehab5/rag-medical">source code on GitHub</a><br>
  Answers are quoted from WHO fact sheets. This is a retrieval demo, not medical advice.</footer>
</main>
<script>
var examples = [
  "What are the symptoms of dengue?",
  "How is tuberculosis treated?",
  "How can malaria be prevented?",
  "What causes anaemia in young children?"
];
var chips = document.getElementById('chips');
examples.forEach(function (t) {
  var c = document.createElement('span');
  c.className = 'chip';
  c.textContent = t;
  c.onclick = function () {
    document.getElementById('q').value = t;
    document.getElementById('f').requestSubmit();
  };
  chips.appendChild(c);
});

var out = document.getElementById('out');
function esc(s) {
  return String(s).replace(/[&<>"]/g, function (c) {
    return ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'})[c];
  });
}

document.getElementById('f').addEventListener('submit', function (e) {
  e.preventDefault();
  var q = document.getElementById('q').value.trim();
  if (q.length < 3) { return; }
  var b = document.getElementById('b');
  b.disabled = true;
  b.textContent = 'Asking...';
  out.innerHTML = '';
  fetch('/ask', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({question: q})
  }).then(function (r) {
    return r.json().then(function (d) { return {ok: r.ok, d: d}; });
  }).then(function (res) {
    if (!res.ok) { throw new Error(res.d.detail || 'Request failed'); }
    var d = res.d;
    var srcs = d.citations.map(function (c, i) {
      return '<li>' + (i + 1) + '. <strong>' + esc(c.title) + '</strong> &mdash; ' +
        '<a href="' + esc(c.source_url) + '" target="_blank" rel="noopener">' + esc(c.source_url) + '</a></li>';
    }).join('');
    out.innerHTML =
      '<div class="card"><p class="label">Answer</p>' +
      '<p class="answer">' + esc(d.answer) + '</p>' +
      '<p class="meta">' + d.citations.length + ' source' + (d.citations.length === 1 ? '' : 's') +
      ' &middot; ' + d.latency_ms + ' ms &middot; ' + esc(d.mode) + '</p></div>' +
      '<div class="card"><p class="label">Sources</p><ul class="sources">' + srcs + '</ul></div>';
  }).catch(function (err) {
    out.innerHTML = '<div class="card"><p class="answer err">' + esc(err.message || err) + '</p></div>';
  }).then(function () {
    b.disabled = false;
    b.textContent = 'Ask';
  });
});
</script>
</body>
</html>
"""


def create_app(index: Index | None = None) -> FastAPI:
    app = FastAPI(title="Medical RAG service", version="1.0.0")
    app.state.index = index

    def current_index() -> Index:
        if app.state.index is None:
            app.state.index = get_index()
        return app.state.index

    @app.get("/", response_class=HTMLResponse)
    def home() -> str:
        return INDEX_HTML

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
