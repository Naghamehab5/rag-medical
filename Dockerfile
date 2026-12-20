FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=8000 \
    RAG_BACKEND=tfidf
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN python fetch_corpus.py \
 && python build_index.py --backend tfidf --corpus who_corpus \
 || (echo "WHO corpus unavailable, indexing the bundled demo documents instead" \
     && python build_index.py --backend tfidf --corpus .)
EXPOSE 8000
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}"]
