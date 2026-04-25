from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    ollama_model: str = "llama3.2:1b"
    chunk_size: int = 500
    chunk_overlap: int = 50
    retrieval_k: int = 4
    query_variants: int = 4
    faiss_index_type: str = "hnsw"
    hnsw_m: int = 32
    vector_cache_dir: str = "storage/faiss"
    candidate_pool_size: int = 10
    final_context_docs: int = 6
    mmr_fetch_k: int = 12
    mmr_lambda_mult: float = 0.5
    compression_chars_per_chunk: int = 280
    max_context_chars: int = 2400
    validate_grounding: bool = True


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    load_dotenv()
    return Settings()
