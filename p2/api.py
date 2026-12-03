from fastapi import FastAPI, HTTPException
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

ask_service = AskService(
    analyzer=analyzer,
    symbol_resolver=symbol_resolver,
    hybrid_retriever=hybrid_retriever,
    generator=generator
)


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

class ContextRequest(BaseModel):
    query: str
    top_k: int = Field(default=3, ge=1, le=20)


@app.post("/context")
def get_context(request: ContextRequest):
    chunks = retriever.retrieve(
        query=request.query,
        top_k=request.top_k
    )
    return {
        "query": request.query,
        "results": chunks
    }


@app.get("/symbols/{symbol_name}")
def get_symbol(symbol_name: str):
    return symbol_resolver.resolve(symbol_name)




class AskRequest(BaseModel):
    question: str
    top_k: int = 5


@app.post("/ask")
def ask(request: AskRequest):
    try:
        return ask_service.answer(
            request.question,
            request.top_k
        )
    except RuntimeError as error:
        raise HTTPException(
            status_code=503,
            detail=str(error)
        )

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


@app.on_event("shutdown")
def shutdown_workspace():
    workspace_manager.shutdown()
