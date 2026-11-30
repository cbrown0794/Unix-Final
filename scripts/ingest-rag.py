#!/usr/bin/env python3
"""Load Markdown/text documents, chunk, locally embed, and upsert to Qdrant."""
import hashlib
import json
import os
import time
import uuid
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

DOCS = Path(os.getenv("DOCUMENTS_DIR", "/documents"))
OLLAMA = os.getenv("OLLAMA_URL", "http://ollama-a:11434").rstrip("/")
MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")
QDRANT = os.getenv("QDRANT_URL", "http://qdrant:6333").rstrip("/")
COLLECTION = os.getenv("QDRANT_COLLECTION", "project_docs")
MIN_CHUNKS = int(os.getenv("MIN_CHUNKS", "25"))
CHUNK_WORDS = int(os.getenv("CHUNK_WORDS", "200"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "30"))
VECTOR_SIZE = 768
NAMESPACE = uuid.UUID("2bf2d944-c1ba-4c59-ae94-a5e87f9a65bb")


def api(method, url, payload=None, allow_404=False):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = Request(url, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urlopen(request, timeout=180) as response:
            content = response.read()
            return json.loads(content) if content else {}
    except HTTPError as error:
        if allow_404 and error.code == 404:
            return None
        raise


def wait_ready(url, label):
    for _ in range(150):
        try:
            with urlopen(url, timeout=3):
                return
        except (HTTPError, URLError, TimeoutError):
            time.sleep(2)
    raise RuntimeError(f"{label} did not become ready at {url}")


def chunks(text):
    words = text.split()
    step = CHUNK_WORDS - CHUNK_OVERLAP
    if step < 1:
        raise ValueError("CHUNK_WORDS must be greater than CHUNK_OVERLAP")
    return [" ".join(words[i : i + CHUNK_WORDS]) for i in range(0, len(words), step)]


def embed(text):
    result = api("POST", f"{OLLAMA}/api/embeddings", {"model": MODEL, "prompt": text})
    vector = result["embedding"]
    if len(vector) != VECTOR_SIZE:
        raise ValueError(f"Expected {VECTOR_SIZE} dimensions, got {len(vector)}")
    return vector


def main():
    files = sorted(path for path in DOCS.rglob("*") if path.is_file() and path.suffix.lower() in {".md", ".txt"})
    if not files:
        raise RuntimeError(f"No Markdown or text files found under {DOCS}")

    sources = {}
    for path in files:
        source = path.relative_to(DOCS).as_posix()
        text = path.read_text(encoding="utf-8", errors="replace")
        current = chunks(text)
        if current:
            sources[source] = current
    count = sum(len(value) for value in sources.values())
    if count < MIN_CHUNKS:
        raise RuntimeError(f"Found {count} chunks, minimum is {MIN_CHUNKS}. Add documents under docs/.")

    wait_ready(f"{QDRANT}/readyz", "Qdrant")
    wait_ready(f"{OLLAMA}/api/tags", "Ollama")
    collection_url = f"{QDRANT}/collections/{COLLECTION}"
    if api("GET", collection_url, allow_404=True) is None:
        api("PUT", collection_url, {"vectors": {"size": VECTOR_SIZE, "distance": "Cosine"}})

    for source, texts in sources.items():
        points = []
        for index, text in enumerate(texts):
            point_id = str(uuid.uuid5(NAMESPACE, f"{source}\0{index}"))
            points.append(
                {
                    "id": point_id,
                    "vector": embed(text),
                    "payload": {
                        "source": source,
                        "chunk_index": index,
                        "text": text,
                        "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                    },
                }
            )
        # Replace this source's previous points, including stale trailing chunks.
        api(
            "POST",
            f"{collection_url}/points/delete?wait=true",
            {"filter": {"must": [{"key": "source", "match": {"value": source}}]}},
        )
        api("PUT", f"{collection_url}/points?wait=true", {"points": points})

    print(f"Ingested {len(files)} documents as {count} chunks into {COLLECTION} with local {MODEL} embeddings.")


if __name__ == "__main__":
    main()
