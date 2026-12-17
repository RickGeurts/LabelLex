"""Runtime config. v0 spike — no env file needed yet, sensible defaults."""
from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LABELLEX_", extra="ignore")

    db_url: str = f"sqlite:///{REPO_ROOT / 'backend' / 'labellex.db'}"
    storage_dir: Path = REPO_ROOT / "storage"
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    # Built SPA (`npm run build`). Served by the backend when present so the
    # desktop app needs no Vite dev server.
    frontend_dist_dir: Path = REPO_ROOT / "frontend" / "dist"

    # v0 single-user — no auth yet. Seed creates this user on startup.
    default_user_id: int = 1
    default_project_id: int = 1

    # Ollama configuration. Override via env: LABELLEX_OLLAMA_BASE_URL,
    # LABELLEX_OLLAMA_MODEL. Default model targets RTX 5070 Ti / 16 GB VRAM.
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:14b-instruct"
    ollama_timeout_seconds: float = 180.0

    # Sibling LoRA Forge instance. The publish endpoint POSTs the project's
    # labelled documents here when the user clicks "Publish to LoRA Forge".
    # Override with LABELLEX_LORA_FORGE_WEBHOOK_URL when LoRA Forge runs
    # somewhere other than the default local port.
    lora_forge_webhook_url: str = (
        "http://127.0.0.1:8001/datasets/labellex-webhook"
    )
    lora_forge_timeout_seconds: float = 30.0

    # Claude API configuration. Set LABELLEX_ANTHROPIC_API_KEY to enable the
    # Claude strategy on the Pre-label clauses + instruments endpoint;
    # the route picks Claude when the request body sets provider="claude"
    # and the key is configured.
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-opus-4-7"


settings = Settings()
settings.storage_dir.mkdir(parents=True, exist_ok=True)
(settings.storage_dir / "uploads").mkdir(parents=True, exist_ok=True)