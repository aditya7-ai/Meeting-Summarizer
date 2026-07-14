# Meeting Summarizer

Upload a meeting recording → get a full transcript, a concise summary, key decisions, and action items (task / owner / due date).

## How it works

```
audio file --> [ASR: faster-whisper or OpenAI Whisper API] --> transcript
transcript --> [LLM: Claude] --> summary + key decisions + action items
                                        |
                                        v
                              stored in meetings_db.json
                                        |
                                        v
                          simple web UI shows past meetings
```

- **Backend**: FastAPI (`backend/main.py`)
- **Transcription** (`backend/transcribe.py`): pluggable — defaults to **faster-whisper** running locally (free, no API key, works offline after the model is downloaded once). Can be switched to the **OpenAI Whisper API** by changing one setting.
- **Summarization** (`backend/summarize.py`): pluggable — defaults to the **free-tier Groq API** (fast, no cost, needs a free API key). Can be switched to **Anthropic Claude** by changing one setting. Either way it's prompted to return structured JSON (summary, key decisions, action items), parsed defensively — if the model wraps JSON in code fences or adds stray text, it still gets extracted safely instead of crashing the request.
- **Storage** (`backend/storage.py`): a small JSON-file "database" — no external DB server to install or misconfigure.
- **Frontend** (`frontend/index.html`): plain HTML/CSS/JS, no build step. Upload a file, watch it process, browse past meetings, see transcript/summary/action items. FastAPI serves this file directly, so the whole app is one process.

## Setup

**1. Install dependencies**
```bash
cd backend
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

**2. Configure your API key**
```bash
cp .env.example .env
```
Open `.env` and set `GROQ_API_KEY` — get a **free** key at https://console.groq.com/keys (no credit card needed). Leave `LLM_BACKEND=groq` and `TRANSCRIPTION_BACKEND=local` as-is unless you want to switch to Claude or OpenAI Whisper (see below).

**3. Run it**
```bash
uvicorn main:app --reload --port 8000
```
Open **http://localhost:8000** in your browser. Upload an audio file (`.mp3`, `.wav`, `.m4a`, `.ogg`, `.flac`) and wait — the first transcription will be slower because faster-whisper downloads its model (~150MB for the default `base` size) the first time it runs.

## Switching LLM backend

By default `LLM_BACKEND=groq` uses Groq's free-tier API — fast, no cost, generous rate limits, just needs a free key from https://console.groq.com/keys.

If you'd rather use Claude instead:
1. In `.env`, set `LLM_BACKEND=anthropic` and fill in `ANTHROPIC_API_KEY` (get one at https://console.anthropic.com/settings/keys — this one is paid).
2. `pip install anthropic` (it's commented out in `requirements.txt` — uncomment it, or just `pip install anthropic==0.34.2`).

Both paths return identical data to the rest of the app, so nothing else needs to change.

## Switching transcription backend

By default `TRANSCRIPTION_BACKEND=local` uses `faster-whisper`, which runs on your CPU and needs no API key, but needs internet access **once** to download the model, and is slower on long files if your machine has no GPU.

If you'd rather use OpenAI's hosted Whisper API instead:
1. In `.env`, set `TRANSCRIPTION_BACKEND=openai` and fill in `OPENAI_API_KEY`.
2. `pip install openai` (it's commented out in `requirements.txt` — uncomment it, or just `pip install openai==1.51.0`).

Both paths return identical data to the rest of the app, so nothing else needs to change.

## Project structure

```
meeting-summarizer/
├── backend/
│   ├── main.py            FastAPI app + routes
│   ├── transcribe.py      ASR (local whisper / OpenAI API)
│   ├── summarize.py       Claude-based summarization
│   ├── storage.py         JSON-file storage
│   ├── config.py          env-based settings
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   └── index.html         upload UI + dashboard (served by FastAPI)
├── tests/
│   └── test_app.py        self-test: full pipeline with mocked ASR/LLM calls
└── README.md
```

## Testing

`tests/test_app.py` exercises the entire pipeline — JSON-parsing robustness, storage read/write, and every API endpoint (upload, list, detail, bad-filetype rejection, 404 handling) — using mocked transcription/LLM calls, so it runs without needing model downloads or a live API key:

```bash
cd backend
python3 ../tests/test_app.py
```

This was run during development and all checks pass. For an end-to-end run with real audio, drop a short recording in through the web UI once your `.env` is configured — that exercises the real faster-whisper + Claude calls together.

## API reference

| Method | Route                  | Description                                  |
|--------|-------------------------|-----------------------------------------------|
| POST   | `/api/meetings`          | Upload audio, returns transcript + summary   |
| GET    | `/api/meetings`          | List all processed meetings (summary view)   |
| GET    | `/api/meetings/{id}`     | Full detail for one meeting                  |
| GET    | `/health`                | Liveness check                               |

## Common pitfalls this avoids

- **"No model present"**: the whisper model loads lazily on first use and is cached as a singleton, with a clear error message (not a silent crash) if it can't load. The `.env.example` documents exactly which model size is used and how to change it.
- **"No dashboard present"**: the frontend is served directly by FastAPI (`app.mount("/", StaticFiles(...))`) so `http://localhost:8000` always shows the dashboard — no separate server or CORS setup required for local use.
- **LLM returns malformed JSON**: `summarize.py` strips markdown code fences and extracts the JSON object defensively, with safe fallbacks, instead of throwing an unhandled exception.
- **Silent failures**: any processing error returns a proper HTTP error with a message instead of a blank page, and orphaned uploads are cleaned up if processing fails.

## Deliverables checklist (per project brief)

- [x] ASR API integration (faster-whisper local, or OpenAI Whisper API)
- [x] Backend to store & process data (FastAPI + JSON storage)
- [x] LLM for summary generation (Groq free-tier by default, or Claude, structured JSON output)
- [x] Optional frontend to upload audio & view summary
- [x] README with setup instructions
- [ ] Demo video — record a short walkthrough of uploading a file and viewing the result once you've run it locally
