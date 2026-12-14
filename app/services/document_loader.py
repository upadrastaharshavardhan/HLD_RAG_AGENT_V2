"""Enhanced document loading + rich metadata extraction (heuristic + optional LLM)."""
from pathlib import Path
from typing import List, Dict, Any, Optional
import re
import json
import logging
from langchain_core.documents import Document
from langchain_community.document_loaders import (
    PyPDFLoader,
    Docx2txtLoader,
    TextLoader,
    UnstructuredMarkdownLoader,
)
from langchain_text_splitters import RecursiveCharacterTextSplitter
from config.settings import settings

logger = logging.getLogger(__name__)

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".doc", ".md", ".txt", ".markdown", ".xlsx"}


def extract_heuristic_metadata(filename: str, first_page_text: str = "") -> Dict[str, Any]:
    """Fast rule-based metadata extraction from filename and first page."""
    name = Path(filename).stem
    meta: Dict[str, Any] = {
        "source_file": filename,
        "document_type": "HLD",
        "title": name.replace("_", " ").replace("-", " "),
        "version": None,
        "component": None,
        "system": None,
        "status": None,
        "last_updated": None,
    }

    # Version
    version_match = re.search(r"(?:v|version[_\s-]?)(\d+(?:\.\d+)*)", name, re.IGNORECASE)
    if not version_match and first_page_text:
        version_match = re.search(r"(?:Version|v)[:\s]*(\d+(?:\.\d+)*)", first_page_text[:800], re.IGNORECASE)
    if version_match:
        meta["version"] = version_match.group(1)

    # Component keywords
    keywords = [
        "ordering", "order", "payment", "billing", "inventory", "catalog",
        "customer", "onboarding", "fulfillment", "shipping", "soa", "api",
        "gateway", "auth", "identity", "notification", "reporting", "analytics",
        "crm", "erp", "oms", "wms", "pos", "checkout", "cart", "subscription",
        "pricing", "promotion", "fraud", "reconciliation", "invoice",
    ]
    lower = (name + " " + first_page_text[:600]).lower()
    for kw in keywords:
        if kw in lower:
            meta["component"] = kw
            break

    # System / domain
    if "soa" in lower:
        meta["system"] = "SOA"
    elif any(x in lower for x in ["oms", "order management", "ordering"]):
        meta["system"] = "Order Management"
    elif any(x in lower for x in ["crm", "customer master", "onboarding"]):
        meta["system"] = "CRM"
    elif any(x in lower for x in ["billing", "payment", "invoice"]):
        meta["system"] = "Billing & Payments"
    elif "inventory" in lower or "wms" in lower:
        meta["system"] = "Inventory / WMS"

    # Status
    status_match = re.search(r"Status[:\s]*(Approved|Draft|Review|Final|Obsolete)", first_page_text[:600], re.IGNORECASE)
    if status_match:
        meta["status"] = status_match.group(1)

    # Date
    date_match = re.search(r"(?:Last Updated|Date|Updated)[:\s]*(\d{4}-\d{2}-\d{2}|\d{1,2}[/-]\d{1,2}[/-]\d{2,4})", first_page_text[:600], re.IGNORECASE)
    if date_match:
        meta["last_updated"] = date_match.group(1)

    return meta


def enrich_metadata_with_llm(meta: Dict[str, Any], text_sample: str) -> Dict[str, Any]:
    """Optional LLM pass to extract cleaner title, key components, interfaces, effort signals."""
    if not settings.enable_llm_metadata or not settings.openai_api_key:
        return meta

    try:
        from app.core.llm import get_llm
        from langchain_core.messages import HumanMessage, SystemMessage

        llm = get_llm(temperature=0)
        prompt = f"""Extract structured metadata from this HLD document excerpt.
Return ONLY valid JSON with these keys (use null if unknown):
- title (clean document title)
- version
- system (e.g. Order Management, Billing & Payments)
- component (primary component)
- key_interfaces (list of main inbound/outbound interfaces)
- impact_signals (list of phrases that indicate high/medium impact)
- effort_signals (any person-day or complexity estimates mentioned)

Document excerpt:
{text_sample[:2500]}
"""
        resp = llm.invoke([
            SystemMessage(content="You are a precise metadata extractor for technical design documents. Output only JSON."),
            HumanMessage(content=prompt),
        ])
        content = resp.content.strip()
        # Clean markdown fences if present
        if content.startswith("```"):
            content = re.sub(r"^```(?:json)?\n?", "", content)
            content = re.sub(r"\n?```$", "", content)
        extracted = json.loads(content)

        # Merge carefully
        for k in ["title", "version", "system", "component"]:
            if extracted.get(k):
                meta[k] = extracted[k]
        if extracted.get("key_interfaces"):
            meta["key_interfaces"] = extracted["key_interfaces"]
        if extracted.get("impact_signals"):
            meta["impact_signals"] = extracted["impact_signals"]
        if extracted.get("effort_signals"):
            meta["effort_signals"] = extracted["effort_signals"]
    except Exception as e:
        logger.warning(f"LLM metadata enrichment failed: {e}")

    return meta


def load_single_document(file_path: Path) -> List[Document]:
    suffix = file_path.suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        return []

    try:
        if suffix == ".pdf":
            loader = PyPDFLoader(str(file_path))
        elif suffix in {".docx", ".doc"}:
            loader = Docx2txtLoader(str(file_path))
        elif suffix in {".md", ".markdown"}:
            loader = UnstructuredMarkdownLoader(str(file_path))
        else:
            loader = TextLoader(str(file_path), encoding="utf-8")

        docs = loader.load()
        first_text = docs[0].page_content if docs else ""
        base_meta = extract_heuristic_metadata(file_path.name, first_text)

        # Optional LLM enrichment on first page only
        if settings.enable_llm_metadata and first_text:
            base_meta = enrich_metadata_with_llm(base_meta, first_text)

        for i, doc in enumerate(docs):
            doc.metadata.update(base_meta)
            doc.metadata["page"] = doc.metadata.get("page", i + 1)
            doc.metadata["file_path"] = str(file_path)

        return docs
    except Exception as e:
        logger.error(f"Failed to load {file_path}: {e}")
        return []


def load_all_documents(docs_dir: Path | None = None) -> List[Document]:
    docs_dir = docs_dir or settings.hld_docs_dir
    all_docs: List[Document] = []

    if not docs_dir.exists():
        logger.warning(f"Documents directory does not exist: {docs_dir}")
        return all_docs

    files = [p for p in docs_dir.rglob("*") if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS]
    logger.info(f"Found {len(files)} candidate documents")

    for fp in files:
        docs = load_single_document(fp)
        all_docs.extend(docs)
        if docs:
            logger.info(f"Loaded {len(docs)} page(s) from {fp.name}")

    return all_docs


def split_documents(documents: List[Document]) -> List[Document]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        separators=["\n## ", "\n### ", "\n\n", "\n", ". ", " ", ""],
        length_function=len,
    )
    chunks = splitter.split_documents(documents)
    for i, chunk in enumerate(chunks):
        chunk.metadata["chunk_id"] = i
        preview = chunk.page_content[:200].replace("\n", " ")
        chunk.metadata["preview"] = preview + ("..." if len(chunk.page_content) > 200 else "")
    return chunks