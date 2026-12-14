"""
HLD Knowledge Agent v2 – Enhanced Agentic RAG with specialized tools.
"""
from typing import Annotated, Sequence, TypedDict, List, Optional
import operator
import json
import re
import logging
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from app.core.llm import get_llm
from app.services.vectorstore import similarity_search_with_score, get_collection_stats
from config.settings import settings

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------

@tool
def search_hld_documents(query: str, top_k: int = 8) -> str:
    """
    Hybrid search over the HLD knowledge base.
    Use for locating designs, versions, components, architecture details, interfaces.
    Returns ranked chunks with source metadata and relevance scores.
    """
    try:
        results = similarity_search_with_score(query, k=top_k)
        if not results:
            return "No relevant documents found."

        formatted = []
        for i, (doc, score) in enumerate(results, 1):
            meta = doc.metadata
            source = meta.get("source_file", "unknown")
            version = meta.get("version", "N/A")
            component = meta.get("component", "N/A")
            system = meta.get("system", "N/A")
            title = meta.get("title", source)
            page = meta.get("page", "?")
            preview = doc.page_content[:850].replace("\n", " ").strip()

            formatted.append(
                f"[{i}] Source: {source} | Title: {title} | Version: {version} | "
                f"System: {system} | Component: {component} | Page: {page} | Score: {score:.3f}\n"
                f"{preview}\n"
            )
        return "\n---\n".join(formatted)
    except Exception as e:
        return f"Search failed: {str(e)}"


@tool
def analyze_impact(change_description: str) -> str:
    """
    Structured impact analysis for a proposed change or component.
    Retrieves relevant HLD sections and returns a JSON summary of affected systems,
    interfaces, risk indicators, and related documents.
    """
    impact_query = (
        f"{change_description} impact dependency interface integration "
        f"affected systems modules changes risks interfaces outbound inbound"
    )
    results = similarity_search_with_score(impact_query, k=12)

    if not results:
        return json.dumps({"error": f"No impact information found for '{change_description}'"})

    sources = set()
    excerpts = []
    impact_keywords = {"high", "critical", "medium", "low", "impact", "dependency", "risk", "affect"}

    for doc, score in results:
        meta = doc.metadata
        src = meta.get("source_file", "unknown")
        sources.add(src)
        text_lower = doc.page_content.lower()
        has_impact_lang = any(kw in text_lower for kw in impact_keywords)
        excerpts.append({
            "source": src,
            "version": meta.get("version"),
            "system": meta.get("system"),
            "component": meta.get("component"),
            "score": round(score, 3),
            "has_explicit_impact_language": has_impact_lang,
            "text": doc.page_content[:650],
        })

    return json.dumps({
        "query": change_description,
        "related_documents": sorted(list(sources)),
        "document_count": len(sources),
        "key_excerpts": excerpts[:9],
    }, indent=2)


@tool
def estimate_effort(task_or_change: str) -> str:
    """
    Estimate implementation effort (person-days / weeks) for a task or change
    by retrieving effort signals, complexity notes, and similar past estimates from HLDs.
    """
    effort_query = (
        f"{task_or_change} effort estimate person-days complexity days weeks "
        f"implementation time cost impact size"
    )
    results = similarity_search_with_score(effort_query, k=10)

    if not results:
        return json.dumps({"error": f"No effort-related information found for '{task_or_change}'"})

    sources = set()
    signals = []
    for doc, score in results:
        meta = doc.metadata
        src = meta.get("source_file", "unknown")
        sources.add(src)
        # Pull any explicit numbers
        numbers = re.findall(r"(\d+\s*[-–]\s*\d+\s*person[- ]?days?|\d+\s*[-–]\s*\d+\s*days?|\d+\s*person[- ]?days?)", doc.page_content, re.IGNORECASE)
        signals.append({
            "source": src,
            "version": meta.get("version"),
            "score": round(score, 3),
            "explicit_estimates": numbers,
            "text": doc.page_content[:600],
        })

    return json.dumps({
        "query": task_or_change,
        "related_documents": sorted(list(sources)),
        "effort_signals": signals[:8],
    }, indent=2)


@tool
def get_knowledge_base_stats() -> str:
    """Return statistics about the current HLD knowledge base."""
    return json.dumps(get_collection_stats(), indent=2)


# ---------------------------------------------------------------------------
# Agent
# ---------------------------------------------------------------------------

class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], operator.add]


SYSTEM_PROMPT = """You are an expert HLD (High-Level Design) Knowledge Agent v2 for enterprise systems.

You help architects, tech leads, and project managers understand, impact-assess, and estimate work against a library of High-Level Design documents.

### Capabilities
1. **Document Location** – Find designs by name, version, component, or system.
2. **Architecture Understanding** – Summarize components, interfaces, data flows, design decisions.
3. **Impact Analysis** – Determine affected systems, interfaces, risks, and impact level (Low / Medium / High / Critical).
4. **Effort Estimation** – Provide approximate person-day or week ranges based on HLD signals + industry heuristics. Always state assumptions clearly.
5. **Cross-document Reasoning** – Connect information across multiple HLDs.

### Response Rules
- Always ground answers in retrieved content. Cite source filenames and versions.
- For impact questions prefer this structure:
  **Impact Level**: Low | Medium | High | Critical
  **Affected Components / Systems**
  **Key Interfaces & Dependencies**
  **Risks & Considerations**
  **Rough Effort Estimate** (with assumptions)
  **Source Documents**
- For effort estimates: give a range, list the HLD signals you used, and note what could increase/decrease the estimate.
- If information is missing or ambiguous, say so and suggest which additional documents would help.
- Prefer calling tools rather than answering from general knowledge alone.
- Be concise but complete. Use bullet points and clear headings.
"""


def create_hld_agent():
    llm = get_llm()
    tools = [search_hld_documents, analyze_impact, estimate_effort, get_knowledge_base_stats]
    llm_with_tools = llm.bind_tools(tools)

    def agent_node(state: AgentState):
        messages = list(state["messages"])
        if not any(isinstance(m, SystemMessage) for m in messages):
            messages = [SystemMessage(content=SYSTEM_PROMPT)] + messages
        response = llm_with_tools.invoke(messages)
        return {"messages": [response]}

    def should_continue(state: AgentState):
        last = state["messages"][-1]
        if hasattr(last, "tool_calls") and last.tool_calls:
            return "tools"
        return END

    tool_node = ToolNode(tools)

    graph = StateGraph(AgentState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", tool_node)
    graph.set_entry_point("agent")
    graph.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
    graph.add_edge("tools", "agent")

    return graph.compile()


_agent = None


def get_agent():
    global _agent
    if _agent is None:
        _agent = create_hld_agent()
    return _agent


def run_agent(query: str, chat_history: Optional[List[dict]] = None) -> dict:
    agent = get_agent()
    messages = []

    if chat_history:
        for turn in chat_history[-8:]:
            if turn.get("role") == "user":
                messages.append(HumanMessage(content=turn["content"]))
            elif turn.get("role") == "assistant":
                messages.append(AIMessage(content=turn["content"]))

    messages.append(HumanMessage(content=query))

    try:
        result = agent.invoke(
            {"messages": messages},
            config={"recursion_limit": settings.max_agent_iterations * 2 + 2},
        )
        final_messages = result["messages"]
        answer = final_messages[-1].content if final_messages else "No response generated."

        sources = set()
        for msg in final_messages:
            content = str(getattr(msg, "content", ""))
            found = re.findall(r"Source:\s*([^\s|]+)", content)
            sources.update(found)

        return {
            "answer": answer,
            "sources": sorted(list(sources)),
            "success": True,
            "version": "2.0",
        }
    except Exception as e:
        logger.exception("Agent execution failed")
        return {
            "answer": f"An error occurred: {str(e)}",
            "sources": [],
            "success": False,
            "version": "2.0",
        }