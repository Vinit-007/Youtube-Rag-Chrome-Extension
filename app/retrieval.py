from __future__ import annotations

import math
import re
from dataclasses import dataclass

from langchain_core.documents import Document

from .config import Settings


@dataclass
class RetrievalResult:
    candidates: list[Document]
    reranked_documents: list[Document]
    compressed_documents: list[Document]
    context: str


def _dedupe_documents(documents: list[Document]) -> list[Document]:
    seen: set[str] = set()
    deduped: list[Document] = []
    for document in documents:
        key = document.page_content.strip()
        if not key or key in seen:
            continue
        seen.add(key)
        deduped.append(document)
    return deduped


def _tokenize(text: str) -> set[str]:
    return {token for token in re.findall(r"[a-z0-9]+", text.lower()) if len(token) > 2}


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def _keyword_overlap_score(question: str, text: str) -> float:
    question_tokens = _tokenize(question)
    text_tokens = _tokenize(text)
    if not question_tokens or not text_tokens:
        return 0.0
    return len(question_tokens & text_tokens) / len(question_tokens)


def retrieve_candidates(vector_store, queries: list[str], settings: Settings) -> list[Document]:
    all_documents: list[Document] = []

    for query in queries:
        similarity_docs = vector_store.similarity_search(query, k=settings.candidate_pool_size)
        mmr_docs = vector_store.max_marginal_relevance_search(
            query,
            k=settings.retrieval_k,
            fetch_k=settings.mmr_fetch_k,
            lambda_mult=settings.mmr_lambda_mult,
        )
        all_documents.extend(similarity_docs)
        all_documents.extend(mmr_docs)

    return _dedupe_documents(all_documents)


def rerank_documents(question: str, documents: list[Document], embeddings, settings: Settings) -> list[Document]:
    if not documents:
        return []

    query_embedding = embeddings.embed_query(question)
    document_embeddings = embeddings.embed_documents([document.page_content for document in documents])

    scored_documents: list[tuple[float, Document]] = []
    for document, document_embedding in zip(documents, document_embeddings):
        semantic_score = _cosine_similarity(query_embedding, document_embedding)
        keyword_score = _keyword_overlap_score(question, document.page_content)
        score = (0.8 * semantic_score) + (0.2 * keyword_score)
        enriched_metadata = dict(document.metadata)
        enriched_metadata["retrieval_score"] = round(score, 4)
        scored_documents.append(
            (
                score,
                Document(page_content=document.page_content, metadata=enriched_metadata),
            )
        )

    scored_documents.sort(key=lambda item: item[0], reverse=True)
    return [document for _, document in scored_documents[: settings.final_context_docs]]


def _best_sentences(question: str, text: str, *, max_chars: int) -> str:
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    if len(sentences) <= 1:
        return text[:max_chars].strip()

    ranked_sentences = sorted(
        sentences,
        key=lambda sentence: (_keyword_overlap_score(question, sentence), len(sentence)),
        reverse=True,
    )

    selected: list[str] = []
    current_length = 0
    for sentence in ranked_sentences:
        clean_sentence = sentence.strip()
        if not clean_sentence:
            continue
        added_length = len(clean_sentence) + (1 if selected else 0)
        if current_length + added_length > max_chars and selected:
            continue
        selected.append(clean_sentence)
        current_length += added_length
        if current_length >= max_chars:
            break

    if not selected:
        return text[:max_chars].strip()
    return " ".join(selected)[:max_chars].strip()


def compress_documents(question: str, documents: list[Document], settings: Settings) -> list[Document]:
    compressed_documents: list[Document] = []
    for document in documents:
        compressed_text = _best_sentences(
            question,
            document.page_content,
            max_chars=settings.compression_chars_per_chunk,
        )
        compressed_documents.append(
            Document(page_content=compressed_text, metadata=dict(document.metadata))
        )
    return compressed_documents


def format_context(documents: list[Document], settings: Settings) -> str:
    parts: list[str] = []
    current_length = 0

    for document in documents:
        chunk_id = document.metadata.get("chunk_id", "chunk-unknown")
        score = document.metadata.get("retrieval_score", "n/a")
        source_url = document.metadata.get("source_url", "unknown-source")
        block = (
            f"[{chunk_id}] score={score} source={source_url}\n"
            f"{document.page_content.strip()}"
        )
        block_length = len(block) + (2 if parts else 0)
        if current_length + block_length > settings.max_context_chars and parts:
            break
        parts.append(block)
        current_length += block_length

    return "\n\n".join(parts)


def build_retrieval_context(
    question: str,
    queries: list[str],
    vector_store,
    embeddings,
    settings: Settings,
) -> RetrievalResult:
    candidates = retrieve_candidates(vector_store, queries, settings)
    reranked_documents = rerank_documents(question, candidates, embeddings, settings)
    compressed_documents = compress_documents(question, reranked_documents, settings)
    context = format_context(compressed_documents, settings)
    return RetrievalResult(
        candidates=candidates,
        reranked_documents=reranked_documents,
        compressed_documents=compressed_documents,
        context=context,
    )
