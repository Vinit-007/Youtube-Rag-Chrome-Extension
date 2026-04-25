from __future__ import annotations

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter


def create_chunks(
    transcript: str,
    *,
    video_id: str,
    source_url: str,
    transcript_language_code: str,
    transcript_language_name: str,
    translated_to_english: bool,
    chunk_size: int,
    chunk_overlap: int,
) -> list[Document]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )

    documents = splitter.create_documents(
        [transcript],
        metadatas=[
            {
                "video_id": video_id,
                "source_url": source_url,
                "transcript_language_code": transcript_language_code,
                "transcript_language_name": transcript_language_name,
                "translated_to_english": translated_to_english,
            }
        ],
    )

    for index, document in enumerate(documents, start=1):
        document.metadata["chunk_id"] = f"chunk-{index}"
        document.metadata["chunk_index"] = index

    return documents
