from __future__ import annotations

from dataclasses import dataclass

from langchain_ollama import OllamaLLM

from .chunking import create_chunks
from .config import Settings
from .embeddings import build_embeddings
from .pre_retrieval import generate_search_queries
from .prompts import ANSWER_GROUNDING_CHECK_PROMPT, QA_PROMPT
from .retrieval import build_retrieval_context
from .vectorstore import build_or_load_vector_store
from .youtube_utils import extract_video_id, fetch_transcript


@dataclass
class AnswerResult:
    video_id: str
    transcript: str
    transcript_language_code: str
    transcript_language_name: str
    translated_to_english: bool
    rewritten_query: str
    retrieval_queries: list[str]
    vector_index_type: str
    used_cached_index: bool
    retrieved_chunk_ids: list[str]
    chunks_created: int
    question: str
    answer: str
    retrieved_context: str


class YouTubeRAGPipeline:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.embeddings = build_embeddings(settings.embedding_model)
        self.llm = OllamaLLM(model=settings.ollama_model)

    def answer_question(self, youtube_url: str, question: str) -> AnswerResult:
        video_id = extract_video_id(youtube_url)
        if not video_id:
            raise ValueError("Invalid YouTube URL")

        transcript_result = fetch_transcript(video_id)
        chunks = create_chunks(
            transcript_result.text,
            video_id=video_id,
            source_url=youtube_url,
            transcript_language_code=transcript_result.language_code,
            transcript_language_name=transcript_result.language_name,
            translated_to_english=transcript_result.translated_to_english,
            chunk_size=self.settings.chunk_size,
            chunk_overlap=self.settings.chunk_overlap,
        )

        vector_store, used_cached_index = build_or_load_vector_store(
            chunks,
            self.embeddings,
            settings=self.settings,
            cache_key=video_id,
        )
        pre_retrieval = generate_search_queries(
            question,
            self.llm,
            num_queries=self.settings.query_variants,
        )
        retrieval_result = build_retrieval_context(
            question,
            pre_retrieval.final_queries,
            vector_store,
            self.embeddings,
            self.settings,
        )
        retrieved_context = retrieval_result.context
        if not retrieved_context.strip():
            answer = "I do not know based on the transcript."
        else:
            final_prompt = QA_PROMPT.format(context=retrieved_context, question=question)
            answer = self.llm.invoke(final_prompt).strip()
            if self.settings.validate_grounding:
                answer = self.llm.invoke(
                    ANSWER_GROUNDING_CHECK_PROMPT.format(
                        context=retrieved_context,
                        question=question,
                        answer=answer,
                    )
                ).strip()

        return AnswerResult(
            video_id=video_id,
            transcript=transcript_result.text,
            transcript_language_code=transcript_result.language_code,
            transcript_language_name=transcript_result.language_name,
            translated_to_english=transcript_result.translated_to_english,
            rewritten_query=pre_retrieval.rewritten_query,
            retrieval_queries=pre_retrieval.final_queries,
            vector_index_type=self.settings.faiss_index_type,
            used_cached_index=used_cached_index,
            retrieved_chunk_ids=[
                document.metadata.get("chunk_id", "chunk-unknown")
                for document in retrieval_result.compressed_documents
            ],
            chunks_created=len(chunks),
            question=question,
            answer=answer,
            retrieved_context=retrieved_context,
        )
