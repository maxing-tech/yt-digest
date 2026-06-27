# Architecture — yt-digest

Technical structure for the v0.1.0 package. This file is the **shape** of the code. For *what* the public surface looks like, see [`API_DESIGN.md`](API_DESIGN.md). For *what* is and isn't in scope, see [`SCOPE.md`](SCOPE.md).

---

## Module structure

```
yt-digest/
├── pyproject.toml
├── README.md
├── LICENSE                       # MIT
├── CHANGELOG.md
├── src/
│   └── yt_digest/
│       ├── __init__.py           # Public exports (digest, types, exceptions, Settings)
│       ├── _downloader.py        # from saas-summarizer .../services/downloader.py
│       ├── _transcriber.py       # from .../transcriber.py
│       ├── _video_info.py        # from .../video_info.py
│       ├── _llm.py               # from .../llm.py (subset)
│       ├── _pipeline.py          # from .../tasks/summarize.py (orchestration only)
│       ├── _settings.py          # NEW: package-owned Settings (pydantic-settings)
│       ├── _errors.py            # NEW: exception hierarchy
│       └── _types.py             # NEW: DigestResult, VideoInfo dataclasses
└── tests/
    ├── conftest.py
    ├── test_pipeline.py          # integration: real YouTube URL end-to-end
    ├── test_downloader.py        # unit: mocked yt-dlp
    ├── test_transcriber.py       # unit: small audio fixture
    └── test_llm.py               # unit: mocked aiohttp
```

**Naming convention:** files prefixed with `_` are **internal**. Only `__init__.py` is the public surface. Users should `import yt_digest` and use the re-exported names, not import from internal modules.

---

## `Settings` class

`Settings` is a `pydantic-settings.BaseSettings` model owned by the package. It mirrors the source app's `core/config.py` settings, scoped to what's needed for library use (no database, no auth, no rate limiter).

```python
# src/yt_digest/_settings.py
from pathlib import Path
from typing import Literal
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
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
    skip_ssl_verify: bool = False  # library use rarely needs this; default False

    # Caching
    audio_cache_dir: Path = Path.home() / ".cache" / "yt-digest" / "audio"
    transcript_cache_dir: Path = Path.home() / ".cache" / "yt-digest" / "transcripts"
    transcript_cache_ttl: int = 86400  # 24h

    # Misc
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
```

**Environment variable prefix:** `YT_DIGEST_`. Examples: `YT_DIGEST_WHISPER_MODEL`, `YT_DIGEST_LMSTUDIO_URL`.

**Defaults match the source app's defaults exactly**, except:
- `audio_cache_dir` and `transcript_cache_dir` use `~/.cache/yt-digest/` (XDG-friendly) instead of the source's project-relative paths.
- `skip_ssl_verify` defaults to `False` (the source defaults to `settings.debug`, but a library doesn't have a "debug mode" — be explicit).

---

## Exception hierarchy

```python
# src/yt_digest/_errors.py

class YtDigestError(Exception):
    """Base class for all yt-digest errors. Catch this for any library error."""


class InvalidURLError(YtDigestError):
    """URL is not a YouTube URL or is malformed."""


class DownloadError(YtDigestError):
    """yt-dlp failed or returned no audio file."""


class TranscriptionError(YtDigestError):
    """faster-whisper failed, returned empty, or the model could not be loaded."""


class LLMError(YtDigestError):
    """LLM provider is unreachable, returned an error, or returned an empty response."""


class ConfigurationError(YtDigestError):
    """Settings are invalid (e.g., unknown model name, unreachable URL on construction)."""
```

`digest()` raises the most specific subclass. Users can catch `YtDigestError` to handle any library error in a single `except` block, or catch a specific subclass for fine-grained control.

---

## Result dataclasses

```python
# src/yt_digest/_types.py
from dataclasses import dataclass


@dataclass(frozen=True)
class VideoInfo:
    title: str
    description: str
    url: str
    thumbnail: str
    links: list[str]   # URLs extracted from description (one per line)


@dataclass(frozen=True)
class DigestResult:
    transcript: str
    summary: str
    short_summary: str | None         # None if include_short_summary=False
    video_info: VideoInfo
    timings: dict[str, float]         # {"download": 1.2, "transcribe": 2.5, "llm": 0.5, "total": 4.2}
    cached: bool                      # True if any cache layer short-circuited the pipeline
```

Both are `frozen=True`. No mutation. No methods beyond auto-generated ones. If a field is "optional," it's a `None` value, not a missing field.

---

## Public exports (`__init__.py`)

```python
# src/yt_digest/__init__.py
from ._types import DigestResult, VideoInfo
from ._errors import (
    YtDigestError,
    DownloadError,
    TranscriptionError,
    LLMError,
    ConfigurationError,
    InvalidURLError,
)
from ._settings import Settings
from ._pipeline import digest

__version__ = "0.1.0"

__all__ = [
    # Function
    "digest",
    # Result types
    "DigestResult",
    "VideoInfo",
    # Configuration
    "Settings",
    # Exceptions
    "YtDigestError",
    "DownloadError",
    "TranscriptionError",
    "LLMError",
    "ConfigurationError",
    "InvalidURLError",
]
```

11 public names total. Anything not in `__all__` is internal.

---

## Async patterns

The source uses `asyncio.get_event_loop().run_in_executor(None, sync_fn)` to wrap blocking `yt-dlp` and `faster-whisper` calls. **This pattern is preserved verbatim.** Do not introduce `aiojobs-yt-dlp` or any other async wrapper library — the source's pattern is sufficient, tested in production, and well-understood.

The pipeline runs `transcribe` and `video_info` in parallel via `asyncio.create_task()`, then awaits the LLM call (which is a single aiohttp request, not streamed).

**Important:** in modern Python (3.10+), `asyncio.get_event_loop()` is deprecated in favor of `asyncio.get_running_loop()`. **Use `asyncio.get_running_loop()`** in the extracted code. The source predates this deprecation in some places — the library should not propagate the older pattern.

---

## Caching strategy

Three levels, matching the source:

| Level | What | Where | Lifetime | Bypass? |
|---|---|---|---|---|
| 1 | Audio file | `Settings.audio_cache_dir` | Forever (manual cleanup) | Delete the file |
| 2 | Transcript file | `Settings.transcript_cache_dir` | `Settings.transcript_cache_ttl` (24h default) | Wait, or delete the file |
| 3 | In-memory transcript | Process-local LRU dict (max 128) | Process lifetime | Restart process |

**Cache key:** SHA-256 of the input URL, truncated to 16 hex chars. Same as the source.

**Cache invalidation:** the library does **not** expose cache management. Users delete files manually if they need to. This is intentional — auto-invalidation policies are out of scope for v0.1.0.

---

## Dependencies

### Production (4 direct deps)

| Package | Version | Used for |
|---|---|---|
| `yt-dlp` | `>=2024.0` | Audio download |
| `faster-whisper` | `>=1.0` | Transcription |
| `aiohttp` | `>=3.9` | LLM HTTP client (LMStudio + Ollama) |
| `pydantic` | `>=2.0` | Settings validation |
| `pydantic-settings` | `>=2.0` | Environment-variable binding for Settings |
| `ffmpeg-python` | `>=0.2` | WAV conversion (only if not using ffmpeg CLI directly) |

That's 6. The source's `requirements.txt` has 21 packages; the library needs 6. **Do not pull in FastAPI, SQLAlchemy, Redis, ARQ, slowapi, alembic, jose, passlib, bcrypt, pytest, etc.** Those are app concerns.

### Optional dev

| Package | Version | Used for |
|---|---|---|
| `pytest` | `>=8.0` | Test runner |
| `pytest-asyncio` | `>=0.23` | Async test support |
| `httpx` | `>=0.27` | Mocking aiohttp in unit tests |

---

## Logging

The library uses stdlib `logging`. The logger name is `yt_digest`. The library does **not** configure logging — the consumer does. By default, the library logs at `INFO` level to a NullHandler.

```python
# In _downloader.py, _transcriber.py, etc.
import logging
logger = logging.getLogger("yt_digest")
```

The maintainer can enable debug logging via:

```python
import logging
logging.getLogger("yt_digest").setLevel(logging.DEBUG)
```

**Do not** introduce `structlog`, `loguru`, or any other logging library. Stdlib is enough.

---

## Pipeline flow (the `digest()` function)

The function in `_pipeline.py` orchestrates:

```
1. Validate URL is YouTube                  → InvalidURLError if not
2. Compute url_hash (SHA-256, 16 chars)
3. Check audio cache                        → return cached audio_path if hit
4. Download audio via yt-dlp                → DownloadError on failure
5. Check transcript file cache              → load if hit, else continue
6. If no transcript: transcribe via Whisper → TranscriptionError on failure
7. In parallel (asyncio.gather):
   a. LLM summarize via LMStudio/Ollama     → LLMError on failure
   b. Get video info via yt-dlp metadata    → warn + return empty on failure
8. (Optional, if include_short_summary=True) → LLM call for short version
9. Build DigestResult, return
```

Note: this is **not** a state machine, not a Celery job, not an ARQ task. It's a single async function. The source's `summarize_pipeline()` is reorganized into this linear flow with the DB layer stripped out (see MIGRATION.md for the exact mapping).

---

## What this file is NOT

This is not a complete reference. It doesn't restate the public API (that's API_DESIGN.md), the scope (that's SCOPE.md), the source mapping (that's MIGRATION.md), or the rules (that's PRINCIPLES.md). It's the **technical shape** of the code — the modules, the types, the patterns. If something isn't here, check the other docs.
