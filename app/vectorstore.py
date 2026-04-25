from __future__ import annotations

import hashlib
import json
from pathlib import Path

from langchain_community.docstore.in_memory import InMemoryDocstore
from langchain_community.vectorstores import FAISS
from langchain_community.vectorstores.faiss import dependable_faiss_import
from langchain_core.documents import Document

from .config import Settings


def _documents_fingerprint(documents: list[Document]) -> str:
    payload = [
        {
            "page_content": document.page_content,
            "metadata": document.metadata,
        }
        for document in documents
    ]
    encoded = json.dumps(payload, sort_keys=True, ensure_ascii=True).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _get_index_directory(settings: Settings, cache_key: str) -> Path:
    return Path(settings.vector_cache_dir) / cache_key


def _load_cached_metadata(index_directory: Path) -> dict | None:
    metadata_path = index_directory / "metadata.json"
    if not metadata_path.exists():
        return None
    return json.loads(metadata_path.read_text(encoding="utf-8"))


def _write_cached_metadata(index_directory: Path, metadata: dict) -> None:
    metadata_path = index_directory / "metadata.json"
    metadata_path.write_text(
        json.dumps(metadata, indent=2, sort_keys=True),
        encoding="utf-8",
    )


def _build_faiss_index(embedding_dimension: int, settings: Settings):
    faiss = dependable_faiss_import()

    if settings.faiss_index_type == "hnsw":
        return faiss.IndexHNSWFlat(embedding_dimension, settings.hnsw_m)

    return faiss.IndexFlatL2(embedding_dimension)


def _create_vector_store(documents: list[Document], embeddings: object, settings: Settings) -> FAISS:
    texts = [document.page_content for document in documents]
    metadatas = [document.metadata for document in documents]
    embedded_documents = embeddings.embed_documents(texts)
    index = _build_faiss_index(len(embedded_documents[0]), settings)

    vector_store = FAISS(
        embedding_function=embeddings,
        index=index,
        docstore=InMemoryDocstore(),
        index_to_docstore_id={},
    )
    vector_store.add_embeddings(
        text_embeddings=list(zip(texts, embedded_documents)),
        metadatas=metadatas,
    )
    return vector_store


def build_or_load_vector_store(
    documents: list[Document],
    embeddings: object,
    *,
    settings: Settings,
    cache_key: str,
) -> tuple[FAISS, bool]:
    index_directory = _get_index_directory(settings, cache_key)
    documents_fingerprint = _documents_fingerprint(documents)
    expected_metadata = {
        "documents_fingerprint": documents_fingerprint,
        "embedding_model": settings.embedding_model,
        "faiss_index_type": settings.faiss_index_type,
        "hnsw_m": settings.hnsw_m,
        "chunk_size": settings.chunk_size,
        "chunk_overlap": settings.chunk_overlap,
    }

    cached_metadata = _load_cached_metadata(index_directory)
    if (
        cached_metadata == expected_metadata
        and (index_directory / "index.faiss").exists()
        and (index_directory / "index.pkl").exists()
    ):
        vector_store = FAISS.load_local(
            str(index_directory),
            embeddings,
            allow_dangerous_deserialization=True,
        )
        return vector_store, True

    vector_store = _create_vector_store(documents, embeddings, settings)
    vector_store.save_local(str(index_directory))
    _write_cached_metadata(index_directory, expected_metadata)
    return vector_store, False


def build_retriever(vector_store: FAISS, *, k: int):
    return vector_store.as_retriever(
        search_type="similarity",
        search_kwargs={"k": k},
    )
