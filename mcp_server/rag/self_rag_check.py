"""Post-retrieval and post-generation validation for RAG and memory recall.

This module adds an explicit safety gate that checks whether retrieved context
is relevant to the query and whether the generated answer is supported by that
retrieved context. If either check fails, the output is marked as blocked and
returned with a visible trace instead of being silently passed through.
"""

from __future__ import annotations

from typing import Any


def _contains_relevant_terms(query: str, text: str, min_overlap_ratio: float = 0.3) -> bool:
    query_terms = {term.lower() for term in query.replace("?", "").split() if term}
    text_terms = {term.lower() for term in text.replace("?", "").split() if term}
    if not query_terms:
        return True
    overlap = len(query_terms & text_terms)
    return overlap / len(query_terms) >= min_overlap_ratio


def _answer_is_supported(query: str, contexts: list[str], answer: str | None) -> bool:
    if not contexts:
        return False

    if answer is None:
        return False

    answer_terms = {term.lower() for term in answer.replace("?", "").split() if term}
    context_text = " ".join(contexts).lower()

    if not answer_terms:
        return False

    evidence_terms = {
        term
        for term in answer_terms
        if term in context_text and term not in {"the", "is", "a", "an", "for", "and", "or", "was"}
    }

    if not evidence_terms:
        return False

    return bool(evidence_terms)


def validate_retrieval_and_answer(
    query: str,
    retrieved_contexts: list[str],
    generated_answer: str | None = None,
    source: str = "RAG",
    min_overlap_ratio: float = 0.3,
) -> dict[str, Any]:
    relevance_check = all(
        _contains_relevant_terms(query, ctx, min_overlap_ratio)
        for ctx in retrieved_contexts
    ) if retrieved_contexts else False

    support_check = _answer_is_supported(query, retrieved_contexts, generated_answer)

    passed = relevance_check and support_check

    trace = []
    if not relevance_check:
        trace.append(f"Relevance check failed: query terms do not sufficiently overlap with retrieved contexts")
    if not support_check:
        if generated_answer is None:
            trace.append("Support check failed: answer is None, cannot verify support")
        else:
            trace.append(f"Support check failed: answer terms not found in contexts")

    return {
        "passed": passed,
        "status": "passed" if passed else "blocked",
        "relevance_check": relevance_check,
        "support_check": support_check,
        "source": source,
        "trace": trace,
    }


def validate_memory_recall_output(
    query: str,
    recalled_memories: list[str],
    generated_answer: str | None = None,
    source: str = "memory-recall",
    min_overlap_ratio: float = 0.3,
) -> dict[str, Any]:
    if not recalled_memories:
        return {
            "passed": False,
            "status": "blocked",
            "relevance_check": False,
            "support_check": False,
            "source": source,
            "trace": ["No memories recalled"],
        }

    relevance_check = all(
        _contains_relevant_terms(query, mem, min_overlap_ratio)
        for mem in recalled_memories
    )

    support_check = _answer_is_supported(query, recalled_memories, generated_answer)

    passed = relevance_check and support_check

    return {
        "passed": passed,
        "status": "passed" if passed else "blocked",
        "relevance_check": relevance_check,
        "support_check": support_check,
        "source": source,
        "trace": [] if passed else ["Memory recall validation failed"],
    }


def validate_memory_recall(
    query: str,
    memories: list[dict[str, Any]],
    min_overlap_ratio: float = 0.3,
) -> dict[str, Any]:
    """Filter recalled memories for relevance to the current query.

    Returns only memories whose content overlaps with the query by at least
    min_overlap_ratio of query terms.
    """
    relevant = []
    filtered = []
    for mem in memories:
        content = mem.get("content", "")
        if _contains_relevant_terms(query, content, min_overlap_ratio):
            relevant.append(mem)
        else:
            filtered.append(mem)

    return {
        "passed": len(relevant) > 0,
        "relevant_count": len(relevant),
        "total_count": len(memories),
        "relevant": relevant,
        "filtered": filtered,
    }
