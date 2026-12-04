from fastapi import FastAPI, HTTPException, Request
from p1.indexer import CodeIndexer
from p2.retriever import CodeRetriever
from p2.symbol_resolver import SymbolResolver
from pydantic import BaseModel, Field
from p2.bm25_retriever import BM25Retriever
from p2.hybrid_retriever import HybridRetriever
from p2.question_analyzer import QuestionAnalyzer
from p2.ask_service import AskService
from pathlib import Path
from p1.workspace_manager import WorkspaceManager
from p2.generator import LLMGenerator
from fastapi.responses import StreamingResponse
import json
from uuid import uuid4
from p2.conversation_store import ConversationStore
import asyncio
from events import event_manager

app = FastAPI(
    title="Inception of Context",
    description="Local code intelligence API",
    version="1.0.0"
)

indexer = CodeIndexer()
retriever = CodeRetriever(indexer)
symbol_resolver = SymbolResolver(indexer)
bm25_retriever = BM25Retriever(indexer)
hybrid_retriever = HybridRetriever(
    retriever,
    bm25_retriever
)

analyzer = QuestionAnalyzer()


workspace_manager = WorkspaceManager(
    indexer=indexer,
    workspace_root="/workspaces"
)


generator = LLMGenerator()
conversation_store = ConversationStore()

ask_service = AskService(
    analyzer=analyzer,
    symbol_resolver=symbol_resolver,
    hybrid_retriever=hybrid_retriever,
    generator=generator,
    conversation_store=conversation_store
)

# part 1

@app.get("/")
def root():
    return {
        "message": "Inception of Context API",
        "status": "running"
    }


@app.get("/status")
def get_status():
    return {
        "status": "running",
        "service": "Architect API"
    }

class WorkspaceSelection(BaseModel):
    path: str

@app.get("/workspace")
def get_workspace():
    return workspace_manager.get_status()


@app.get("/workspace/directories")
def get_directories(path: str = ""):
    try:
        return {
            "current_path": path,
            "directories": workspace_manager.list_directories(path)
        }
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@app.post("/workspace/select")
def select_workspace(request: WorkspaceSelection):
    try:
        return workspace_manager.select_workspace(request.path)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@app.on_event("/shutdown")
def shutdown_workspace():
    workspace_manager.shutdown()

@app.get("/files")
def get_files():
    return {
        "files": indexer.get_indexing_stats()["files"]
    }


@app.get("/chunks")
def get_chunks():
    return indexer.store.get_all_chunks()


@app.get("/stats")
def get_stats():
    return indexer.get_indexing_stats()


# part 2

class ContextRequest(BaseModel):
    query: str
    top_k: int = Field(default=3, ge=1, le=20)


@app.post("/context")
def get_context(request: ContextRequest):
    chunks = retriever.retrieve(
        query=request.query,
        top_k=request.top_k
    )
    event_manager.record(
        "p2",
        "context.retrieved",
        {
            "chunks": len(chunks),
            "top_k": request.top_k,
            "source": "context_endpoint"
        }
    )
    return {
        "query": request.query,
        "results": chunks
    }


@app.get("/symbols/{symbol_name}")
def get_symbol(symbol_name: str):
    result = symbol_resolver.resolve(symbol_name)
    event_manager.record(
        "p2",
        "symbol.resolved",
        {
            "matches": len(result.get("matches", []))
        }
    )
    return result



class AskRequest(BaseModel):
    question: str
    session_id: str | None = None
    top_k: int = 5


@app.post("/ask")
def ask(request: AskRequest):
    session_id = request.session_id or str(uuid4())

    try:
        return ask_service.answer(
            question=request.question,
            session_id=session_id,
            top_k=request.top_k
        )
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error))


@app.post("/ask/stream")
def ask_stream(request: AskRequest):
    session_id = request.session_id or str(uuid4())

    def generate():
        try:
            yield json.dumps({
                "type": "session",
                "data": session_id
            }) + "\n"

            for token in ask_service.answer_stream(
                request.question,
                session_id,
                request.top_k
            ):
                yield json.dumps({
                    "type": "token",
                    "data": token
                }) + "\n"

            yield json.dumps({"type": "done"}) + "\n"

        except Exception as error:
            yield json.dumps({
                "type": "error",
                "data": str(error)
            }) + "\n"

    return StreamingResponse(
        generate(),
        media_type="application/x-ndjson"
    )

@app.get("/sessions/{session_id}")
def get_session(session_id: str):
    return {
        "session_id": session_id,
        "messages": conversation_store.get_history(session_id)
    }

@app.delete("/sessions/{session_id}")
def delete_session(session_id: str):
    conversation_store.delete_session(session_id)
    event_manager.record(
        "p2",
        "session.deleted",
        {"session_id": session_id}
    )

    return {
        "session_id": session_id,
        "status": "deleted"
    }



@app.get("/events/history")
def get_event_history(
    limit: int = 100,
    source: str | None = None,
    after_id: int | None = None
):
    try:
        return {
            "events": event_manager.get_events(
                limit=limit,
                source=source,
                after_id=after_id
            )
        }
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@app.get("/events")
async def events(request: Request):
    queue = await event_manager.subscribe()
    last_event_id = request.headers.get("last-event-id", "0")
    try:
        cursor = int(last_event_id)
        if cursor < 0:
            raise ValueError
    except ValueError as error:
        event_manager.unsubscribe(queue)
        raise HTTPException(
            status_code=400,
            detail="Last-Event-ID must be a non-negative integer."
        ) from error

    try:
        history = event_manager.get_events(
            limit=1000,
            after_id=cursor if cursor else None
        )
    except Exception:
        event_manager.unsubscribe(queue)
        raise
    latest_id = cursor

    async def event_stream():
        nonlocal latest_id
        try:
            for message in history:
                latest_id = message["id"]
                yield (
                    f"id: {message['id']}\n"
                    f"event: {message['event']}\n"
                    f"data: {json.dumps(message)}\n\n"
                )

            while True:
                if await request.is_disconnected():
                    break

                try:
                    message = await asyncio.wait_for(
                        queue.get(),
                        timeout=15
                    )
                    if message["id"] <= latest_id:
                        continue
                    latest_id = message["id"]

                    yield (
                        f"id: {message['id']}\n"
                        f"event: {message['event']}\n"
                        f"data: {json.dumps(message)}\n\n"
                    )

                except asyncio.TimeoutError:
                    yield ": keep-alive\n\n"

        finally:
            event_manager.unsubscribe(queue)

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )


#part 3

from p3.patch_service import PatchLoopService
from pathlib import Path
from pydantic import BaseModel, Field
from fastapi import HTTPException
import os


class PatchRequest(BaseModel):
    task: str = Field(min_length=1, max_length=4000)
    workspace: str = "."
    max_attempts: int = Field(default=3, ge=1, le=3)


@app.post("/patch-loop")
def patch_loop(request: PatchRequest):
    root = Path(
        os.getenv("IOC_WORKSPACE_ROOT", "/workspaces")
    ).resolve()

    workspace = (root / request.workspace).resolve()

    if not workspace.is_relative_to(root):
        raise HTTPException(400, "Workspace must be inside the configured root.")

    if not workspace.is_dir():
        raise HTTPException(404, "Workspace not found.")

    try:
        service = PatchLoopService()

        return service.run(
            task=request.task,
            workspace=workspace,
            max_attempts=request.max_attempts
        )

    except Exception as error:
        raise HTTPException(500, str(error)) from error
