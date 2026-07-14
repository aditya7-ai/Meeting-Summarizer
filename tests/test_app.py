"""
Self-test: exercises the whole backend without needing a real whisper model
download or a live Anthropic API key (neither is available in this sandbox).
It monkeypatches transcribe_audio() and summarize_transcript() so we can
verify: imports work, FastAPI wiring works, storage persists correctly,
JSON parsing/extraction logic works, and the API responses have the right
shape end-to-end.
"""
import sys
import os
import json

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

os.environ["GROQ_API_KEY"] = "gsk-test-fake"  # so summarize.py doesn't early-exit
os.environ["LLM_BACKEND"] = "groq"

import transcribe
import summarize
import main
from fastapi.testclient import TestClient

# ---- 1. Unit test: JSON extraction handles clean JSON, fenced JSON, and messy text ----
print("[1] Testing _extract_json robustness...")
assert summarize._extract_json('{"summary": "ok", "key_decisions": [], "action_items": []}')["summary"] == "ok"
assert summarize._extract_json('```json\n{"summary": "ok2"}\n```')["summary"] == "ok2"
assert summarize._extract_json('Here you go:\n{"summary": "ok3"}\nHope that helps!')["summary"] == "ok3"
print("    OK")

print("[1b] Testing long-transcript truncation...")
long_transcript = "This is a very long transcript. " * 5000
prepared = summarize._prepare_transcript_for_prompt(long_transcript)
assert len(prepared) < len(long_transcript)
assert "[transcript truncated" in prepared
print("    OK")

# ---- 2. Monkeypatch transcribe_audio so we don't need a real whisper model ----
def fake_transcribe(path):
    return {
        "text": "Alice: We agreed to launch the beta next Friday. Bob will handle QA sign-off by Wednesday.",
        "segments": [{"start": 0.0, "end": 5.2, "text": "Alice: We agreed to launch the beta next Friday."}],
    }

# ---- 3. Monkeypatch the Groq call inside summarize.py ----
class FakeMessage:
    def __init__(self, content):
        self.content = content

class FakeChoice:
    def __init__(self, content):
        self.message = FakeMessage(content)

class FakeChatResponse:
    def __init__(self, content):
        self.choices = [FakeChoice(content)]

class FakeCompletions:
    def create(self, **kwargs):
        assert "messages" in kwargs and kwargs["messages"][0]["role"] == "system"
        return FakeChatResponse(json.dumps({
            "summary": "The team agreed on a beta launch date and assigned QA responsibility.",
            "key_decisions": ["Launch the beta next Friday"],
            "action_items": [{"task": "Complete QA sign-off", "owner": "Bob", "due": "Wednesday"}],
        }))

class FakeChat:
    def __init__(self):
        self.completions = FakeCompletions()

class FakeGroq:
    def __init__(self, api_key=None):
        self.chat = FakeChat()

print("[2] Patching transcribe/Groq client with fakes...")
transcribe.transcribe_audio = fake_transcribe
main.transcribe_audio = fake_transcribe

import groq as groq_module
groq_module.Groq = FakeGroq
print("    OK")

# ---- 4. Exercise storage.py directly ----
print("[3] Testing storage.py read/write...")
import storage
test_record = {"id": "test123", "filename": "x.mp3", "created_at": "2026-01-01T00:00:00", "summary": "s", "action_items": []}
storage.save_meeting(test_record)
assert storage.get_meeting("test123")["filename"] == "x.mp3"
assert any(m["id"] == "test123" for m in storage.list_meetings())
print("    OK")

# ---- 5. Full API test via FastAPI TestClient ----
print("[4] Testing FastAPI endpoints end-to-end...")
client = TestClient(main.app)

r = client.get("/health")
assert r.status_code == 200 and r.json()["status"] == "ok"

# Fake small audio file (content doesn't matter, transcribe is mocked)
fake_audio_bytes = b"RIFF....WAVEfake-audio-data"
r = client.post(
    "/api/meetings",
    files={"file": ("meeting1.wav", fake_audio_bytes, "audio/wav")},
)
assert r.status_code == 200, r.text
data = r.json()
assert data["summary"].startswith("The team agreed")
assert data["action_items"][0]["owner"] == "Bob"
assert data["action_items"][0]["due"] == "Wednesday"
meeting_id = data["id"]
print("    upload -> OK, meeting_id =", meeting_id)

r = client.get("/api/meetings")
assert r.status_code == 200
listing = r.json()
assert any(m["id"] == meeting_id for m in listing)
print("    list -> OK,", len(listing), "meeting(s)")

r = client.get(f"/api/meetings/{meeting_id}")
assert r.status_code == 200
assert r.json()["transcript"].startswith("Alice:")
print("    detail -> OK")

# Reject bad file type
r = client.post("/api/meetings", files={"file": ("notes.txt", b"hello", "text/plain")})
assert r.status_code == 400
print("    bad-filetype rejection -> OK")

# 404 for missing meeting
r = client.get("/api/meetings/does-not-exist")
assert r.status_code == 404
print("    404 handling -> OK")

print("\nALL TESTS PASSED")
