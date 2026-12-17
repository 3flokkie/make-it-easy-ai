"""One place that builds the Gemini client for the reel pipeline.

Vertex AI (Google Cloud, pays from the project's trial credits) is used when GOOGLE_CLOUD_PROJECT is set
in the environment or in scripts/.env; auth comes from Application Default Credentials (setup_adc.sh).
Otherwise falls back to the AI Studio key GEMINI_API_KEY.
"""
import os
from pathlib import Path
from google import genai

ENV = Path(__file__).resolve().parent / ".env"


def env(name: str, default: str | None = None) -> str | None:
    if os.environ.get(name):
        return os.environ[name]
    if ENV.exists():
        for line in ENV.read_text().splitlines():
            if line.startswith(name + "="):
                return line.split("=", 1)[1].strip().strip('"').strip("'") or default
    return default


def use_vertex() -> bool:
    return bool(env("GOOGLE_CLOUD_PROJECT"))


def make_client(api_version: str | None = None) -> genai.Client:
    opts = {"api_version": api_version} if api_version else None
    if use_vertex():  # Vertex has its own API versions (v1 / v1beta1); AI Studio's "v1beta" does not apply there
        return genai.Client(vertexai=True, project=env("GOOGLE_CLOUD_PROJECT"),
                            location=env("GOOGLE_CLOUD_LOCATION", "global"))
    key = env("GEMINI_API_KEY")
    if not key:
        raise SystemExit("no Gemini credentials: set GOOGLE_CLOUD_PROJECT (Vertex) or GEMINI_API_KEY in scripts/.env")
    return genai.Client(api_key=key, http_options=opts)


def model(kind: str) -> str:
    """kind: 'tts' | 'image'. Override with GEMINI_TTS_MODEL / GEMINI_IMAGE_MODEL."""
    if kind == "tts":
        return env("GEMINI_TTS_MODEL", "gemini-2.5-flash-tts" if use_vertex() else "gemini-2.5-flash-preview-tts")
    if kind == "image":
        return env("GEMINI_IMAGE_MODEL", "gemini-3-pro-image")
    raise ValueError(kind)
