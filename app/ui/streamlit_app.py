"""Streamlit UI for HLD Knowledge Agent v2."""
import streamlit as st
import requests
import os
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).parent.parent.parent.resolve()
sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import settings

API_BASE = os.getenv("API_BASE_URL", f"http://localhost:{settings.api_port}")

st.set_page_config(
    page_title="HLD Knowledge Agent v2",
    page_icon="📐",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("📐 HLD Knowledge Agent v2")
st.caption("Hybrid search • Impact analysis • Effort estimation • Multi-document reasoning")

# Sidebar
with st.sidebar:
    st.header("Knowledge Base")
    try:
        resp = requests.get(f"{API_BASE}/stats", timeout=5)
        if resp.ok:
            stats = resp.json()
            st.metric("Indexed Chunks", stats.get("document_count", 0))
            st.caption(f"Collection: `{stats.get('collection_name', 'n/a')}`")
            st.caption(f"Version: {stats.get('version', '2.0')} | Hybrid α={stats.get('hybrid_alpha', 0.65)}")
        else:
            st.warning("API not reachable")
    except Exception:
        st.warning("Cannot reach API. Start the FastAPI server first.")

    st.divider()
    st.subheader("Actions")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🔄 Re-ingest", use_container_width=True):
            with st.spinner("Ingesting…"):
                r = requests.post(f"{API_BASE}/ingest", params={"reset": False}, timeout=600)
                if r.ok:
                    st.success("Done")
                    st.rerun()
                else:
                    st.error(r.text)
    with col2:
        if st.button("🗑️ Reset+", use_container_width=True):
            with st.spinner("Resetting…"):
                r = requests.post(f"{API_BASE}/ingest", params={"reset": True}, timeout=600)
                if r.ok:
                    st.success("Done")
                    st.rerun()
                else:
                    st.error(r.text)

    st.divider()
    st.markdown("**Supported**  \nPDF • DOCX • MD • TXT")
    st.markdown(f"**Docs folder**  \n`{settings.hld_docs_dir}`")

# Chat
if "messages" not in st.session_state:
    st.session_state.messages = []

with st.expander("💡 Example questions", expanded=not st.session_state.messages):
    st.markdown("""
- Find SOA Ordering v11.2 and summarize its architecture
- What is the impact of changing the payment gateway?
- How much effort would it take to add a new alternative payment method?
- List all outbound interfaces from the Ordering service
- Compare impact of changes in Customer Onboarding vs Payment Gateway
- What risks are mentioned for the Temporal dependency?
""")

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("sources"):
            st.caption("Sources: " + ", ".join(msg["sources"]))

if prompt := st.chat_input("Ask about HLD documents, impact, or effort…"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Analyzing knowledge base…"):
            try:
                history = [
                    {"role": m["role"], "content": m["content"]}
                    for m in st.session_state.messages[:-1]
                ]
                r = requests.post(
                    f"{API_BASE}/query",
                    json={"query": prompt, "chat_history": history},
                    timeout=180,
                )
                if r.ok:
                    data = r.json()
                    answer = data.get("answer", "No answer.")
                    sources = data.get("sources", [])
                    st.markdown(answer)
                    if sources:
                        st.caption("Sources: " + ", ".join(sources))
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer,
                        "sources": sources,
                    })
                else:
                    st.error(f"API error {r.status_code}: {r.text}")
            except Exception as e:
                st.error(f"Request failed: {e}")