import json
import os
import socket
from typing import AsyncGenerator, List, Dict, Any

import httpx
from fastapi import FastAPI
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

app = FastAPI(title="Unix-Final RAG Web App")
app.mount("/static", StaticFiles(directory="static"), name="static")

OLLAMA_LB_URL = os.getenv("OLLAMA_LB_URL", "http://nginx:8080")
OLLAMA_DIRECT_URLS = [
    u.strip() for u in os.getenv("OLLAMA_DIRECT_URLS", "http://ollama-a:11434,http://ollama-b:11434").split(",") if u.strip()
]
QDRANT_URL = os.getenv("QDRANT_URL", "http://qdrant:6333")
COLLECTION_NAME = os.getenv("QDRANT_COLLECTION", "rag_docs")
LLM_MODEL = os.getenv("LLM_MODEL", "llama3.2:3b")
EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text:v1.5")
CONTAINER_ID = socket.gethostname()


class ChatRequest(BaseModel):
    query: str
    top_k: int = 4


def sse_event(event: str, data: Any) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


async def get_embedding(client: httpx.AsyncClient, text: str) -> List[float] | None:
    targets = [OLLAMA_LB_URL] + OLLAMA_DIRECT_URLS
    for base in targets:
        try:
            resp = await client.post(
                f"{base}/api/embeddings",
                json={"model": EMBED_MODEL, "prompt": text},
                timeout=httpx.Timeout(connect=2.5, read=25.0, write=5.0, pool=5.0),
            )
            if resp.status_code == 200:
                emb = resp.json().get("embedding")
                if emb:
                    return emb
        except Exception:
            continue
    return None


async def retrieve_sources(client: httpx.AsyncClient, query: str, top_k: int) -> List[Dict[str, Any]]:
    vector = await get_embedding(client, query)
    if vector:
        try:
            resp = await client.post(
                f"{QDRANT_URL}/collections/{COLLECTION_NAME}/points/query",
                json={"query": vector, "limit": top_k, "with_payload": True},
                timeout=httpx.Timeout(connect=2.5, read=10.0, write=5.0, pool=5.0),
            )
            if resp.status_code == 200:
                points = resp.json().get("result", {}).get("points", [])
                return [
                    {
                        "id": str(p.get("id", "")),
                        "score": round(float(p.get("score", 0.0)), 4),
                        "source": (p.get("payload") or {}).get("source", "unknown"),
                        "chunk": (p.get("payload") or {}).get("chunk_id", ""),
                        "text": (p.get("payload") or {}).get("text", ""),
                    }
                    for p in points
                ]
        except Exception:
            pass

    # Keyword fallback from Qdrant if embedding replicas are offline
    try:
        resp = await client.post(
            f"{QDRANT_URL}/collections/{COLLECTION_NAME}/points/scroll",
            json={"limit": 30, "with_payload": True, "with_vector": False},
            timeout=httpx.Timeout(connect=2.0, read=8.0, write=5.0, pool=5.0),
        )
        if resp.status_code == 200:
            terms = {w.lower() for w in query.split() if len(w) > 3}
            points = resp.json().get("result", {}).get("points", [])
            scored = []
            for p in points:
                payload = p.get("payload") or {}
                txt = payload.get("text", "")
                hits = sum(1 for t in terms if t in txt.lower())
                if hits > 0 or not terms:
                    scored.append((hits, p))
            scored.sort(key=lambda x: x[0], reverse=True)
            return [
                {
                    "id": str(p.get("id", "")),
                    "score": float(hits),
                    "source": (p.get("payload") or {}).get("source", "unknown"),
                    "chunk": (p.get("payload") or {}).get("chunk_id", ""),
                    "text": (p.get("payload") or {}).get("text", ""),
                }
                for hits, p in scored[:top_k]
            ]
    except Exception:
        pass
    return []


async def stream_rag_response(query: str, top_k: int) -> AsyncGenerator[str, None]:
    yield sse_event("meta", {"web_replica": CONTAINER_ID})

    async with httpx.AsyncClient() as client:
        sources = await retrieve_sources(client, query, top_k)
        yield sse_event("sources", {"sources": sources})

        context_block = "\n\n".join(
            f"[{i+1}] ({s['source']}): {s['text']}" for i, s in enumerate(sources) if s.get("text")
        )
        if context_block:
            prompt = (
                "Answer the user's question using ONLY the context snippets below. "
                "Cite snippet numbers like [1]. If the context does not contain the answer, say so clearly.\n\n"
                f"Context:\n{context_block}\n\nQuestion: {query}\nAnswer:"
            )
        else:
            prompt = (
                "No vector context was retrieved (database empty or offline). "
                f"Answer concisely and note that no indexed documents matched.\n\nQuestion: {query}\nAnswer:"
            )

        payload = {
            "model": LLM_MODEL,
            "prompt": prompt,
            "stream": True,
            "options": {"temperature": 0.2, "num_ctx": 4096},
        }

        targets = [OLLAMA_LB_URL] + OLLAMA_DIRECT_URLS
        streamed_any = False

        for base in targets:
            try:
                async with client.stream(
                    "POST",
                    f"{base}/api/generate",
                    json=payload,
                    timeout=httpx.Timeout(connect=3.0, read=90.0, write=10.0, pool=5.0),
                ) as resp:
                    if resp.status_code != 200:
                        continue
                    async for line in resp.aiter_lines():
                        if not line:
                            continue
                        chunk = json.loads(line)
                        token = chunk.get("response", "")
                        if token:
                            streamed_any = True
                            yield sse_event("token", {"token": token})
                        if chunk.get("done"):
                            yield sse_event("done", {"status": "online", "replica": CONTAINER_ID})
                            return
            except Exception:
                if streamed_any:
                    yield sse_event(
                        "degraded",
                        {
                            "status": "degraded",
                            "message": "Inference replica disconnected mid-stream. Showing retrieved source snippets below.",
                        },
                    )
                    yield sse_event("done", {"status": "degraded", "replica": CONTAINER_ID})
                    return
                continue

        fallback_msg = (
            "All LLM inference replicas are currently offline. "
            "Operating in degraded retrieval-only mode — review the retrieved source passages below."
        )
        yield sse_event("degraded", {"status": "degraded", "message": fallback_msg})
        yield sse_event("done", {"status": "degraded", "replica": CONTAINER_ID})


@app.get("/")
async def index():
    return FileResponse("static/index.html")


@app.get("/health")
async def health():
    return {"status": "ok", "replica": CONTAINER_ID}


@app.post("/api/chat")
async def chat(req: ChatRequest):
    return StreamingResponse(
        stream_rag_response(req.query.strip(), req.top_k),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "X-Web-Replica": CONTAINER_ID,
        },
    )
