# YouTube RAG Assistant Extension

This folder contains a Chrome extension frontend for the local Python RAG backend.

## How it works

1. The extension runs on YouTube watch pages.
2. When a video starts playing, it shows an `Ask this video` launcher.
3. Your question is sent to a local backend running on `http://127.0.0.1:8765`.
4. The backend uses the Python RAG pipeline to answer from the transcript.

## Run the local backend

Use a working Python environment and start:

```bash
python -m app.server
```

The server exposes:

- `GET /health`
- `POST /api/ask`

## Load the extension in Chrome

1. Open `chrome://extensions`
2. Enable `Developer mode`
3. Click `Load unpacked`
4. Select this `chrome-extension` folder

## Optional configuration

Open the extension options page if you want to point the extension to a different backend URL.
