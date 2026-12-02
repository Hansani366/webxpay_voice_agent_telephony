"""Settings, read once from the environment (.env in the working directory).

See sample.env for every variable. Any new variable must also be added to
sample.env and to the .env on the server.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(".env")


def env(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name, default)
    # docker compose may keep the quotes from KEY="value" lines
    return value.strip().strip('"').strip("'") if value else value


# ---------- Worker / LiveKit ----------
# Must match the agent name in the LiveKit SIP dispatch rule
AI_AGENT_NAME = env("AI_AGENT_NAME", "hutch-webxpay-final-english-ai-agent")
PORT = int(env("PORT", "8081"))

# ---------- Gemini Live (Vertex AI) ----------
LLM_MODEL = env("GEMINI_MODEL", "gemini-3.8-live")
LLM_VOICE = env("GEMINI_VOICE", "Kore")
LLM_TEMPERATURE = float(env("GEMINI_TEMPERATURE", "0.6"))
# Leave unset to use the plugin's default Live API version
LLM_API_VERSION = env("GEMINI_API_VERSION") or None
# Gemini audio features (best practice 1). Off by default: turn on only after a
# test call shows the model accepts them, or every call fails at connect.
# Proactive audio: the model decides when to answer (ignores audio not meant for it).
# Affective dialog: the model matches its tone to how the caller speaks.
LLM_PROACTIVE_AUDIO = (env("GEMINI_PROACTIVE_AUDIO", "false") or "").lower() == "true"
LLM_AFFECTIVE_DIALOG = (env("GEMINI_AFFECTIVE_DIALOG", "false") or "").lower() == "true"
GCP_PROJECT = env("VERTEX_PROJECT") or env("GOOGLE_CLOUD_PROJECT", "webxpay-new")
GCP_LOCATION = env("VERTEX_LOCATION") or env("GOOGLE_CLOUD_LOCATION", "us-central1")

# ---------- PBX MCP server ----------
MCP_SERVER_URL = env("MCP_SERVER_URL")
MCP_API_KEY = env("MCP_API_KEY") or ""

# PBX extensions for each WebxPay team. All default to TRANSFER_EXTENSION.
DEFAULT_EXTENSION = env("TRANSFER_EXTENSION", "923")
TEAM_EXTENSIONS = {
    "support": env("TRANSFER_EXTENSION_SUPPORT") or DEFAULT_EXTENSION,
    "settlement": env("TRANSFER_EXTENSION_SETTLEMENT") or DEFAULT_EXTENSION,
    "technical": env("TRANSFER_EXTENSION_TECHNICAL") or DEFAULT_EXTENSION,
    "sales": env("TRANSFER_EXTENSION_SALES") or DEFAULT_EXTENSION,
}

# Seconds of caller silence before the agent re-asks its last question. A second
# silence ends the call. 8, not 5: callers need time to find dates and IDs.
SILENCE_TIMEOUT_S = float(env("SILENCE_TIMEOUT_S", "8"))

# ---------- Langfuse (all three empty = tracing off) ----------
LANGFUSE_PUBLIC_KEY = env("LANGFUSE_PUBLIC_KEY")
LANGFUSE_SECRET_KEY = env("LANGFUSE_SECRET_KEY")
LANGFUSE_BASE_URL = env("LANGFUSE_BASE_URL") or env("LANGFUSE_HOST")

# ---------- WebxPay Platform API ----------
WEBXPAY_API_URL = (env("WEBXPAY_API_URL") or "").rstrip("/")
WEBXPAY_API_EMAIL = env("WEBXPAY_API_EMAIL")
WEBXPAY_API_PASSWORD = env("WEBXPAY_API_PASSWORD")
WEBXPAY_API_TIMEOUT_S = float(env("WEBXPAY_API_TIMEOUT_S", "2.0"))
# Failed writes (cases, leads, call records) are saved here as JSONL.
# Relative to the working directory (the project root; /app in Docker).
LOCAL_RECORDS_DIR = Path(env("LOCAL_RECORDS_DIR", "logs"))
