"""FastAPI application – HLD Knowledge Agent v2."""
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional
import shutil
import logging

from config.settings import settings
from app.services.ingestion import ingest_documents
from app.services.vectorstore import get_collection_stats
from app.agents.hld_agent import run_agent

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="HLD Knowledge Agent API v2",
    description="Agentic RAG for High-Level Design documents – search, impact analysis, effort estimation.",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class QueryRequest(BaseModel):
    query: str = Field(..., min_length=3)
    chat_history: Optional[List[dict]] = None


class QueryResponse(BaseModel):
    answer: str
    sources: List[str] = []
    success: bool = True
    version: str = "2.0"


class IngestResponse(BaseModel):
    success: bool
    message: str
    raw_pages: int = 0
    chunk_count: int = 0
    collection_stats: dict = {}


@app.get("/health")
def health():
    return {"status": "ok", "service": "hld-knowledge-agent", "version": "2.0"}


@app.get("/stats")
def stats():
    return get_collection_stats()


@app.post("/query", response_model=QueryResponse)
def query(req: QueryRequest):
    if not settings.openai_api_key:
        raise HTTPException(status_code=500, detail="OPENAI_API_KEY is not configured.")
    result = run_agent(req.query, req.chat_history)
    return QueryResponse(**result)


@app.post("/ingest", response_model=IngestResponse)
def ingest(reset: bool = False):
    result = ingest_documents(reset=reset)
    return IngestResponse(**result)


@app.post("/upload")
async def upload_files(files: List[UploadFile] = File(...)):
    saved = []
    for f in files:
        dest = settings.hld_docs_dir / f.filename
        with open(dest, "wb") as buffer:
            shutil.copyfileobj(f.file, buffer)
        saved.append(f.filename)
    return {
        "message": f"Uploaded {len(saved)} file(s). Call POST /ingest to index them.",
        "files": saved,
    }


@app.get("/")
def root():
    return {
        "service": "HLD Knowledge Agent",
        "version": "2.0",
        "docs": "/docs",
        "endpoints": {
            "query": "POST /query",
            "ingest": "POST /ingest?reset=false",
            "upload": "POST /upload",
            "stats": "GET /stats",
            "health": "GET /health",
        },
    }