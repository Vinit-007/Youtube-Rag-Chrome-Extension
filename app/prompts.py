from __future__ import annotations

from langchain_core.prompts import PromptTemplate


QA_PROMPT = PromptTemplate(
    template=(
        "You are a careful assistant answering questions about a YouTube transcript.\n"
        "Use only the provided context.\n"
        "Do not add outside facts or assumptions.\n"
        "If the context is insufficient, reply exactly: I do not know based on the transcript.\n"
        "Cite supporting chunks inline using their ids like [chunk-2].\n"
        "If multiple claims are made, support each with citations.\n"
        "Keep the answer concise and grounded.\n\n"
        "Context:\n{context}\n\n"
        "Question: {question}\n"
        "Answer:"
    ),
    input_variables=["context", "question"],
)


QUERY_REWRITE_PROMPT = PromptTemplate(
    template=(
        "You improve search queries for a retrieval system over YouTube transcripts.\n"
        "Rewrite the user question into one concise search query.\n"
        "Preserve meaning, key entities, and topic constraints.\n"
        "Return only the rewritten query.\n\n"
        "Question: {question}\n"
        "Rewritten query:"
    ),
    input_variables=["question"],
)


MULTI_QUERY_PROMPT = PromptTemplate(
    template=(
        "You generate multiple diverse retrieval queries for a YouTube transcript search system.\n"
        "Given the question below, produce {num_queries} short search queries that cover:\n"
        "- the main intent\n"
        "- important entities or subjects\n"
        "- possible paraphrases\n"
        "- related wording the speaker may have used\n\n"
        "Return one query per line and nothing else.\n\n"
        "Question: {question}\n"
        "Queries:"
    ),
    input_variables=["question", "num_queries"],
)


ANSWER_GROUNDING_CHECK_PROMPT = PromptTemplate(
    template=(
        "You are validating whether an answer is fully grounded in the provided transcript context.\n"
        "If the answer is fully supported, return it unchanged.\n"
        "If any part is unsupported, rewrite the answer so it only includes supported claims.\n"
        "If the context does not support an answer, reply exactly: I do not know based on the transcript.\n"
        "Preserve inline citations like [chunk-3] where possible.\n\n"
        "Context:\n{context}\n\n"
        "Question: {question}\n\n"
        "Draft answer:\n{answer}\n\n"
        "Validated answer:"
    ),
    input_variables=["context", "question", "answer"],
)
