#!/usr/bin/env python3
"""CLI ingestion for HLD Knowledge Agent v2."""
import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent.resolve()
sys.path.insert(0, str(PROJECT_ROOT))

from app.services.ingestion import ingest_documents
from config.settings import settings


def main():
    parser = argparse.ArgumentParser(description="Ingest HLD documents (v2)")
    parser.add_argument("--docs-dir", type=str, default=None)
    parser.add_argument("--reset", action="store_true")
    args = parser.parse_args()

    docs_dir = Path(args.docs_dir) if args.docs_dir else None
    print(f"Ingesting from: {docs_dir or settings.hld_docs_dir}")
    print(f"Reset: {args.reset}")
    print(f"LLM metadata enrichment: {settings.enable_llm_metadata}")

    result = ingest_documents(docs_dir=docs_dir, reset=args.reset)
    print("\nResult:")
    for k, v in result.items():
        print(f"  {k}: {v}")

    if not result.get("success"):
        sys.exit(1)


if __name__ == "__main__":
    main()