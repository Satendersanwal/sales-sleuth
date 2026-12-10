"""HTTP API. The answer is streamed as server-sent events."""
import json
import logging
import os
import threading
import time
from collections import defaultdict, deque

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from . import config
from .agent import build_agent, make_tools, run_agent
from .db import connect, seed_orders
from .overview import weekly_revenue
from .rag import GeminiEmbedder, ensure_vector_index, index_documents

log = logging.getLogger("sales-sleuth")
app = FastAPI(title="SalesSleuth")

_db = None
_db_lock = threading.Lock()
_agent = None
_agent_lock = threading.Lock()
_recent_requests: dict[str, deque] = defaultdict(deque)


def get_db():
    """Connect once, loading the sample data the first time."""
    global _db
    with _db_lock:
        if _db is None:
            db = connect(os.environ["MONGODB_URI"])
            seed_orders(db)
            _db = db
        return _db


def create_agent():
    """Embed the documents on first run and build the agent."""
    from langchain_google_genai import ChatGoogleGenerativeAI

    key = os.environ["GOOGLE_API_KEY"]
    db = get_db()
    embedder = GeminiEmbedder(key)
    index_documents(db, embedder)
    ensure_vector_index(db)
    llm = ChatGoogleGenerativeAI(model=config.CHAT_MODEL, google_api_key=key, temperature=0, max_retries=2, timeout=45)
    return build_agent(llm, make_tools(db, embedder))


def get_agent():
    global _agent
    with _agent_lock:
        if _agent is None:
            _agent = create_agent()
        return _agent


def check_rate_limit(client: str) -> None:
    now = time.time()
    recent = _recent_requests[client]
    while recent and now - recent[0] > 3600:
        recent.popleft()
    if len(recent) >= config.RATE_LIMIT_PER_HOUR:
        raise HTTPException(429, "Too many questions from your network. Try again in an hour.")
    recent.append(now)


def friendly_error(error: Exception) -> str:
    """Explain common failures without leaking connection strings or keys."""
    text = f"{type(error).__name__} {error}".lower()
    if "429" in text or "resource_exhausted" in text or "quota" in text:
        return "The free Gemini limit has been reached. Please try again later."
    if "api key" in text or "api_key" in text or "permission_denied" in text:
        return "The Gemini API key was rejected. Check GOOGLE_API_KEY."
    if "serverselectiontimeout" in text or "authentication failed" in text or "configurationerror" in text:
        return "Could not connect to the database. Check MONGODB_URI and Atlas network access."
    if "503" in text or "unavailable" in text or "overloaded" in text:
        return "Gemini is overloaded right now. Please try again in a minute."
    if "timeout" in text or "timed out" in text or "deadline" in text:
        return "Gemini took too long to respond. Please try again."
    # The error's type is safe to show; its message might contain a connection string.
    return f"Something went wrong while answering ({type(error).__name__}). Please try again."


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=300)


@app.get("/api/health")
def health():
    missing = config.missing_settings()
    return {"ready": not missing, "missing": missing}


@app.get("/api/overview")
def overview():
    if not os.getenv("MONGODB_URI"):
        raise HTTPException(503, "The server is missing: MONGODB_URI")
    try:
        return {"weeks": weekly_revenue(get_db())}
    except Exception as error:
        log.exception("Overview failed")
        raise HTTPException(503, friendly_error(error)) from None


@app.post("/api/ask")
def ask(body: Question, request: Request):
    missing = config.missing_settings()
    if missing:
        raise HTTPException(503, f"The server is missing: {', '.join(missing)}")
    forwarded = request.headers.get("x-forwarded-for", "")
    check_rate_limit(forwarded.split(",")[0].strip() or (request.client.host if request.client else "unknown"))

    def events():
        try:
            for event in run_agent(get_agent(), body.question):
                yield f"data: {json.dumps(event)}\n\n"
        except Exception as error:
            log.exception("Question failed")
            yield f"data: {json.dumps({'type': 'error', 'message': friendly_error(error)})}\n\n"

    return StreamingResponse(events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})
