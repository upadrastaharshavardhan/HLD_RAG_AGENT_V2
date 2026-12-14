"""Ingestion orchestration for v2."""
from pathlib import Path
from typing import Optional
import logging
from app.services.document_loader import load_all_documents, split_documents
from app.services.vectorstore import build_vectorstore, get_collection_stats
from config.settings import settings

logger = logging.getLogger(__name__)


def ingest_documents(docs_dir: Optional[Path] = None, reset: bool = False) -> dict:
    docs_dir = docs_dir or settings.hld_docs_dir
    logger.info(f"Starting v2 ingestion from: {docs_dir}")

    raw_docs = load_all_documents(docs_dir)
    if not raw_docs:
        return {
            "success": False,
            "message": f"No supported documents found in {docs_dir}",
            "document_count": 0,
            "chunk_count": 0,
        }

    chunks = split_documents(raw_docs)
    logger.info(f"Created {len(chunks)} chunks from {len(raw_docs)} pages")

    build_vectorstore(chunks, reset=reset)
    stats = get_collection_stats()

    return {
        "success": True,
        "message": "Ingestion completed successfully (v2)",
        "raw_pages": len(raw_docs),
        "chunk_count": len(chunks),
        "collection_stats": stats,
    }