from __future__ import annotations

import argparse

from .config import get_settings
from .rag_chain import YouTubeRAGPipeline


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Ask questions about a YouTube video transcript.")
    parser.add_argument("--url", required=True, help="YouTube video URL")
    parser.add_argument("--question", required=True, help="Question to ask about the transcript")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    pipeline = YouTubeRAGPipeline(get_settings())
    result = pipeline.answer_question(args.url, args.question)

    print(f"Video ID: {result.video_id}")
    print(
        "Transcript source language: "
        f"{result.transcript_language_name} ({result.transcript_language_code})"
    )
    print(f"Translated to English: {result.translated_to_english}")
    print(f"Rewritten query: {result.rewritten_query}")
    print("Retrieval queries:")
    for query in result.retrieval_queries:
        print(f"- {query}")
    print(f"Vector index type: {result.vector_index_type}")
    print(f"Used cached index: {result.used_cached_index}")
    print("Retrieved chunks:")
    for chunk_id in result.retrieved_chunk_ids:
        print(f"- {chunk_id}")
    print(f"Chunks created: {result.chunks_created}")
    print("\n--- AI Answer ---\n")
    print(result.answer)


if __name__ == "__main__":
    main()
