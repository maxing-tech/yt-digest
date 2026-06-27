from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Package configuration. Reads from YT_DIGEST_* environment variables."""

    model_config = SettingsConfigDict(
        env_prefix="YT_DIGEST_",
        case_sensitive=False,
        extra="ignore",
    )

    # Whisper
    whisper_model: Literal["tiny", "base", "small", "medium", "large-v3"] = "tiny"
    whisper_device: Literal["auto", "cpu", "cuda"] = "auto"
    whisper_compute_type: Literal["auto", "int8", "float16", "int8_float16"] = "auto"

    # LLM — LMStudio
    llm_provider: Literal["auto", "lmstudio", "ollama"] = "auto"
    lmstudio_url: str = "http://127.0.0.1:1234"
    lmstudio_model: str = "qwen3.5-2b"

    # LLM — Ollama
    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"

    # LLM behavior
    llm_timeout: int = 120
    llm_max_tokens: int = 800

    # yt-dlp
    cookies_file: str | None = None
    skip_ssl_verify: bool = False

    # Caching
    audio_cache_dir: Path = Path.home() / ".cache" / "yt-digest" / "audio"
    transcript_cache_dir: Path = Path.home() / ".cache" / "yt-digest" / "transcripts"
    transcript_cache_ttl: int = 86400  # 24h

    # Misc
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
