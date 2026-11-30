from fastapi import FastAPI, HTTPException
from p1.indexer import CodeIndexer

app = FastAPI(
    title="Inception of Context",
    description="Local code intelligence API",
    version="1.0.0"
)

indexer = CodeIndexer()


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
        "files": inception-of-contex.p1.indexer.get_indexing_stats()["files"]
    }


@app.get("/chunks")
def get_chunks():
    return p1.indexer.store.get_all_chunks()


@app.get("/stats")
def get_stats():
    return indexer.get_indexing_stats()
