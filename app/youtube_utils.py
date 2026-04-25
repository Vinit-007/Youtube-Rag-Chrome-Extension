from __future__ import annotations

import re
from dataclasses import dataclass

from youtube_transcript_api import NoTranscriptFound, TranscriptsDisabled, YouTubeTranscriptApi


VIDEO_ID_PATTERN = r"(?:v=|/|embed/|youtu\.be/)([0-9A-Za-z_-]{11})"


@dataclass(frozen=True)
class TranscriptResult:
    text: str
    language_code: str
    language_name: str
    translated_to_english: bool


def extract_video_id(url: str) -> str | None:
    match = re.search(VIDEO_ID_PATTERN, url)
    return match.group(1) if match else None


def _join_transcript_snippets(transcript_snippets) -> str:
    return " ".join(chunk.text for chunk in transcript_snippets)


def fetch_transcript(video_id: str) -> TranscriptResult:
    ytt = YouTubeTranscriptApi()

    try:
        transcript_list = ytt.list(video_id)
    except TranscriptsDisabled as exc:
        raise ValueError("Transcripts are disabled for this video.") from exc

    try:
        transcript = transcript_list.find_transcript(["en", "en-US"])
        transcript_snippets = transcript.fetch()
        return TranscriptResult(
            text=_join_transcript_snippets(transcript_snippets),
            language_code=getattr(transcript, "language_code", "en"),
            language_name=getattr(transcript, "language", "English"),
            translated_to_english=False,
        )
    except NoTranscriptFound:
        pass

    for available_transcript in transcript_list:
        try:
            translated_transcript = available_transcript.translate("en")
            transcript_snippets = translated_transcript.fetch()
            return TranscriptResult(
                text=_join_transcript_snippets(transcript_snippets),
                language_code=getattr(available_transcript, "language_code", "unknown"),
                language_name=getattr(available_transcript, "language", "Unknown"),
                translated_to_english=True,
            )
        except Exception:
            continue

    try:
        transcript = next(iter(transcript_list))
    except StopIteration as exc:
        raise ValueError("No transcripts were found for this video.") from exc

    transcript_snippets = transcript.fetch()
    return TranscriptResult(
        text=_join_transcript_snippets(transcript_snippets),
        language_code=getattr(transcript, "language_code", "unknown"),
        language_name=getattr(transcript, "language", "Unknown"),
        translated_to_english=False,
    )
