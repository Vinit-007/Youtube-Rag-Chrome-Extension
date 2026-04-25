from __future__ import annotations

import json
from dataclasses import asdict
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .config import get_settings
from .rag_chain import YouTubeRAGPipeline


PIPELINE = YouTubeRAGPipeline(get_settings())


class RAGRequestHandler(BaseHTTPRequestHandler):
    server_version = "YouTubeRAGServer/1.0"

    def _write_json(self, status: HTTPStatus, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self) -> None:
        self.send_response(HTTPStatus.NO_CONTENT)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()

    def do_GET(self) -> None:
        if self.path == "/health":
            self._write_json(
                HTTPStatus.OK,
                {
                    "status": "ok",
                    "service": "youtube-rag",
                },
            )
            return

        self._write_json(
            HTTPStatus.NOT_FOUND,
            {"error": "Not found"},
        )

    def do_POST(self) -> None:
        if self.path != "/api/ask":
            self._write_json(
                HTTPStatus.NOT_FOUND,
                {"error": "Not found"},
            )
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(content_length)
            payload = json.loads(raw_body.decode("utf-8"))
            youtube_url = payload["youtube_url"].strip()
            question = payload["question"].strip()
            if not youtube_url or not question:
                raise ValueError("youtube_url and question are required.")

            result = PIPELINE.answer_question(youtube_url, question)
            response_payload = asdict(result)
            response_payload["citations"] = result.retrieved_chunk_ids
            self._write_json(HTTPStatus.OK, response_payload)
        except Exception as exc:
            self._write_json(
                HTTPStatus.BAD_REQUEST,
                {
                    "error": str(exc),
                },
            )

    def log_message(self, format: str, *args) -> None:
        return


def run_server(host: str = "127.0.0.1", port: int = 8765) -> None:
    server = ThreadingHTTPServer((host, port), RAGRequestHandler)
    print(f"YouTube RAG server listening at http://{host}:{port}")
    server.serve_forever()


if __name__ == "__main__":
    run_server()
