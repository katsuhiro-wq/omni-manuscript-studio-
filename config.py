"""Configuration settings for OmniManuscript Studio (OMS)."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
REFERENCES_DIR = DATA_DIR / "references"
GUIDELINES_DIR = DATA_DIR / "guidelines"

# Runtime mutable storage in /tmp to ensure fast local I/O without iCloud sync latency
STORAGE_DIR = Path("/tmp/oms_storage")
STORAGE_DIR.mkdir(parents=True, exist_ok=True)

# Default Model & API Settings
DEFAULT_GEMINI_MODEL = os.environ.get("DEFAULT_GEMINI_MODEL", "gemini-1.5-flash")
GEMINI_API_URL_TEMPLATE = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"

# Server Host Gemini Key & Authorization Passcode
# Admin's key can be set via GEMINI_API_KEY environment variable
SERVER_GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
# Passcode required for others to use Admin's key (set via AI_ACCESS_PASSCODE env var)
AI_ACCESS_PASSCODE = os.environ.get("AI_ACCESS_PASSCODE", "oms-auth-2026")

# Optional Basic Auth (Default disabled for local convenience)
DISABLE_AUTH = os.environ.get("DISABLE_AUTH", "true").lower() in ("true", "1", "yes")
AUTH_USERS = {
    os.environ.get("OMS_ADMIN_USER", "admin"): os.environ.get("OMS_ADMIN_PASSWORD", "oms2026"),
    os.environ.get("OMS_GUEST_USER", "reviewer"): os.environ.get("OMS_GUEST_PASSWORD", "demo2026")
}

# Server Config
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "5055"))
DEBUG = os.environ.get("DEBUG", "true").lower() in ("true", "1", "yes")
