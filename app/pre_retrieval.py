from __future__ import annotations

from dataclasses import dataclass

from langchain_core.documents import Document

from .prompts import MULTI_QUERY_PROMPT, QUERY_REWRITE_PROMPT


@dataclass
class PreRetrievalResult:
    original_question: str
    rewritten_query: str
    generated_queries: list[str]
    final_queries: list[str]


def _normalize_query(query: str) -> str:
    return " ".join(query.strip().split())


def _dedupe_keep_order(items: list[str]) -> list[str]:
    seen: set[str] = set()
    deduped: list[str] = []
    for item in items:
        normalized = _normalize_query(item)
        key = normalized.casefold()
        if not normalized or key in seen:
            continue
        seen.add(key)
        deduped.append(normalized)
    return deduped


def _parse_query_lines(raw_text: str) -> list[str]:
    candidates: list[str] = []
    for line in raw_text.splitlines():
        cleaned = line.strip().lstrip("-").strip()
        if not cleaned:
            continue
        if ". " in cleaned[:4]:
            _, _, cleaned = cleaned.partition(". ")
        candidates.append(cleaned)
    return _dedupe_keep_order(candidates)


def generate_search_queries(question: str, llm, *, num_queries: int) -> PreRetrievalResult:
    rewritten_query = _normalize_query(
        llm.invoke(QUERY_REWRITE_PROMPT.format(question=question))
    )

    generated_raw = llm.invoke(
        MULTI_QUERY_PROMPT.format(question=question, num_queries=num_queries)
    )
    generated_queries = _parse_query_lines(generated_raw)

    final_queries = _dedupe_keep_order([question, rewritten_query, *generated_queries])
    return PreRetrievalResult(
        original_question=question,
        rewritten_query=rewritten_query,
        generated_queries=generated_queries,
        final_queries=final_queries,
    )


def retrieve_with_query_variants(retriever, queries: list[str]) -> list[Document]:
    deduped_docs: list[Document] = []
    seen_contents: set[str] = set()

    for query in queries:
        for doc in retriever.invoke(query):
            key = doc.page_content.strip()
            if not key or key in seen_contents:
                continue
            seen_contents.add(key)
            deduped_docs.append(doc)

    return deduped_docs
