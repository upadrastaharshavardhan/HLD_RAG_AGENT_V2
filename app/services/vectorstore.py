"""Chroma vector store + simple hybrid (vector + BM25) retrieval."""
from pathlib import Path
from typing import List, Optional, Tuple
import logging
from langchain_core.documents import Document
from langchain_chroma import Chroma
from rank_bm25 import BM25Okapi
from app.core.embeddings import get_embeddings
from config.settings import settings

logger = logging.getLogger(__name__)

# In-memory BM25 index (rebuilt on ingest / startup)
_bm25_index: Optional[BM25Okapi] = None
_bm25_docs: List[Document] = []


def get_vectorstore() -> Chroma:
    embeddings = get_embeddings()
    return Chroma(
        collection_name=settings.chroma_collection_name,
        embedding_function=embeddings,
        persist_directory=str(settings.vectorstore_dir),
    )


def build_vectorstore(chunks: List[Document], reset: bool = False) -> Chroma:
    global _bm25_index, _bm25_docs

    persist_dir = settings.vectorstore_dir
    if reset and persist_dir.exists():
        import shutil
        logger.info("Resetting existing vector store...")
        shutil.rmtree(persist_dir)
        persist_dir.mkdir(parents=True, exist_ok=True)

    embeddings = get_embeddings()
    logger.info(f"Creating vector store with {len(chunks)} chunks...")

    vs = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        collection_name=settings.chroma_collection_name,
        persist_directory=str(persist_dir),
    )

    # Build BM25
    _bm25_docs = chunks
    tokenized = [doc.page_content.lower().split() for doc in chunks]
    _bm25_index = BM25Okapi(tokenized) if tokenized else None
    logger.info("Vector store + BM25 index built.")
    return vs


def _ensure_bm25():
    """Lazy rebuild of BM25 from Chroma if needed (after restart)."""
    global _bm25_index, _bm25_docs
    if _bm25_index is not None:
        return
    try:
        vs = get_vectorstore()
        # Pull a reasonable number of docs for BM25 (Chroma doesn't give easy full dump for huge sets)
        data = vs.get(include=["documents", "metadatas"])
        docs = []
        for text, meta in zip(data["documents"] or [], data["metadatas"] or []):
            docs.append(Document(page_content=text, metadata=meta or {}))
        if docs:
            _bm25_docs = docs
            tokenized = [d.page_content.lower().split() for d in docs]
            _bm25_index = BM25Okapi(tokenized)
            logger.info(f"Rebuilt BM25 index with {len(docs)} documents")
    except Exception as e:
        logger.warning(f"Could not rebuild BM25: {e}")


def hybrid_search(query: str, k: int = 10) -> List[Tuple[Document, float]]:
    """
    Hybrid retrieval: weighted combination of vector similarity and BM25.
    Returns list of (Document, combined_score).
    """
    _ensure_bm25()
    vs = get_vectorstore()
    alpha = settings.hybrid_alpha
    k_fetch = max(k * 3, 20)

    # Vector results
    vector_results = vs.similarity_search_with_score(query, k=k_fetch)
    # Chroma returns distance (lower = better). Convert to similarity-ish score.
    vector_scores = {}
    for doc, dist in vector_results:
        # Convert L2 / cosine distance to a 0-1-ish score
        sim = 1.0 / (1.0 + float(dist))
        key = (doc.metadata.get("source_file", ""), doc.metadata.get("chunk_id", id(doc)))
        vector_scores[key] = (doc, sim)

    # BM25 results
    bm25_scores = {}
    if _bm25_index and _bm25_docs:
        tokens = query.lower().split()
        scores = _bm25_index.get_scores(tokens)
        # Normalize
        max_s = max(scores) if max(scores) > 0 else 1.0
        for i, s in enumerate(scores):
            if s > 0:
                doc = _bm25_docs[i]
                key = (doc.metadata.get("source_file", ""), doc.metadata.get("chunk_id", id(doc)))
                bm25_scores[key] = (doc, float(s) / max_s)

    # Merge
    all_keys = set(vector_scores.keys()) | set(bm25_scores.keys())
    combined = []
    for key in all_keys:
        doc_v, v_score = vector_scores.get(key, (None, 0.0))
        doc_b, b_score = bm25_scores.get(key, (None, 0.0))
        doc = doc_v or doc_b
        if doc is None:
            continue
        score = alpha * v_score + (1 - alpha) * b_score
        combined.append((doc, score))

    combined.sort(key=lambda x: x[1], reverse=True)
    return combined[:k]


def similarity_search(query: str, k: int = 8) -> List[Document]:
    results = hybrid_search(query, k=k)
    return [doc for doc, _ in results]


def similarity_search_with_score(query: str, k: int = 8) -> List[Tuple[Document, float]]:
    return hybrid_search(query, k=k)


def get_collection_stats() -> dict:
    try:
        vs = get_vectorstore()
        count = vs._collection.count()
        return {
            "collection_name": settings.chroma_collection_name,
            "document_count": count,
            "persist_directory": str(settings.vectorstore_dir),
            "hybrid_alpha": settings.hybrid_alpha,
            "version": "2.0",
        }
    except Exception as e:
        return {"error": str(e), "document_count": 0, "version": "2.0"}