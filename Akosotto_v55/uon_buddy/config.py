"""
UON Buddy — Configuration & API Key Manager
Save your OpenAI key once; run.py will prompt if it's missing.
"""
import os, json

_HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(_HERE, "config.json")

def get_api_key() -> str:
    """Return the OpenAI API key, or '' if not configured."""
    # 1. Environment variable takes priority
    key = os.environ.get("OPENAI_API_KEY", "").strip()
    if key and key.startswith("sk-"):
        return key
    # 2. config.json in same folder
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r") as f:
                return json.load(f).get("openai_api_key", "")
        except Exception:
            pass
    return ""

def save_api_key(key: str):
    """Persist the API key to config.json."""
    data = {}
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r") as f:
                data = json.load(f)
        except Exception:
            pass
    data["openai_api_key"] = key.strip()
    with open(CONFIG_FILE, "w") as f:
        json.dump(data, f, indent=2)

def has_api_key() -> bool:
    return bool(get_api_key())

def get_model() -> str:
    """Return the configured GPT model (default: gpt-3.5-turbo)."""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r") as f:
                return json.load(f).get("model", "gpt-3.5-turbo")
        except Exception:
            pass
    return "gpt-3.5-turbo"

# ── ElevenLabs ──────────────────────��──────────────────────
def get_elevenlabs_key() -> str:
    key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if key:
        return key
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r") as f:
                return json.load(f).get("elevenlabs_api_key", "")
        except Exception:
            pass
    return ""

def save_elevenlabs_key(key: str):
    data = {}
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r") as f:
                data = json.load(f)
        except Exception:
            pass
    data["elevenlabs_api_key"] = key.strip()
    with open(CONFIG_FILE, "w") as f:
        json.dump(data, f, indent=2)

def has_elevenlabs_key() -> bool:
    return bool(get_elevenlabs_key())

def get_elevenlabs_voice_id() -> str:
    """Default voice (used when no mood is active)."""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r") as f:
                return json.load(f).get("elevenlabs_voice_id", "EdSc7Rqj0vR1yLIIJFMY")
        except Exception:
            pass
    return "EdSc7Rqj0vR1yLIIJFMY"   # Akosotto default voice

# Mood → voice mapping
_MOOD_DEFAULTS: dict = {
    "stressed": "UgBBYS2sOqTuMpoF3BR0",  # Mark   — serious male
    "happy":    "kPzsL2i3teMYv0FxEYQ6",  # Brittney — upbeat female
    "sad":      "F2OOWcJMWhX8wCsyT0oR",  # Diana  — calm female
    "confused": "F2OOWcJMWhX8wCsyT0oR",  # Diana  — calm female (shared)
}

def get_mood_voice_ids() -> dict:
    """Return {mood: voice_id} for all 4 moods."""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r") as f:
                stored = json.load(f).get("mood_voices", {})
            return {m: stored.get(m, _MOOD_DEFAULTS.get(m, "")) for m in _MOOD_DEFAULTS}
        except Exception:
            pass
    return dict(_MOOD_DEFAULTS)

def get_mood_voice_id(mood: str) -> str:
    """Return voice_id for a specific mood, or '' if not configured."""
    return get_mood_voice_ids().get(mood, "")

def save_mood_voice_ids(voice_map: dict):
    """Persist mood → voice_id mapping to config.json."""
    data = {}
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r") as f:
                data = json.load(f)
        except Exception:
            pass
    existing = data.get("mood_voices", {})
    existing.update({k: v.strip() for k, v in voice_map.items() if k in _MOOD_DEFAULTS})
    data["mood_voices"] = existing
    with open(CONFIG_FILE, "w") as f:
        json.dump(data, f, indent=2)
