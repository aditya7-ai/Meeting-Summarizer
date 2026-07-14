"""
Central configuration. Reads settings from environment variables (and a .env
file if present) so nothing is hard-coded.
"""
import os
from dotenv import load_dotenv

load_dotenv()

# --- LLM backend (summarization) ---
# "groq"      -> free-tier Groq API (fast, needs a free GROQ_API_KEY)
# "anthropic" -> Claude API (paid, needs ANTHROPIC_API_KEY)
LLM_BACKEND = os.getenv("LLM_BACKEND", "groq")

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5")

# --- Transcription backend ---
# "local"  -> faster-whisper, runs on your machine, no API key needed
# "openai" -> OpenAI Whisper API, needs OPENAI_API_KEY
TRANSCRIPTION_BACKEND = os.getenv("TRANSCRIPTION_BACKEND", "local")
WHISPER_MODEL_SIZE = os.getenv("WHISPER_MODEL_SIZE", "base")  # tiny/base/small/medium/large-v3
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

# --- Storage ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
DB_FILE = os.path.join(BASE_DIR, "meetings_db.json")

os.makedirs(UPLOAD_DIR, exist_ok=True)
