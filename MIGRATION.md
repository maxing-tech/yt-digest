# Migration — source to package

This is the **file-by-file map** from the source app to the new library. Read this before extracting any code. The source remains untouched during this work.

---

## Source location

```
/home/max/saas-summarizer/
```

Specifically, the Python source is at:
```
/home/max/saas-summarizer/backend/app/
```

The `frontend/`, `tests/`, `audio/`, `transcripts/`, `data/` directories, the root `README.md`, `ARCHITECTURE.md`, `DESIGN.md`, `docker-compose.yml`, and the `Dockerfile` are **not** part of the library. They are app concerns.

---

## Source → target mapping

| Source file | Target file | Action |
|---|---|---|
| `backend/app/services/downloader.py` (69 lines) | `src/yt_digest/_downloader.py` | Extract, decouple from `app.core.config.settings`. |
| `backend/app/services/transcriber.py` (98 lines) | `src/yt_digest/_transcriber.py` | Extract, decouple from `app.core.config.settings`. |
| `backend/app/services/video_info.py` (58 lines) | `src/yt_digest/_video_info.py` | Extract, decouple from `app.core.config.settings`. |
| `backend/app/services/llm.py` (161 lines) | `src/yt_digest/_llm.py` | Extract subset (drop QA, drop app branding, keep LMStudio + Ollama auto-detection). |
| `backend/app/tasks/summarize.py` (189 lines) | `src/yt_digest/_pipeline.py` | Extract `summarize_pipeline()` orchestration only — strip DB, ARQ, UsageLog, all app concerns. |
| (none — new code) | `src/yt_digest/_settings.py` | NEW. Package-owned `Settings` (pydantic-settings). |
| (none — new code) | `src/yt_digest/_errors.py` | NEW. Exception hierarchy. |
| (none — new code) | `src/yt_digest/_types.py` | NEW. `DigestResult`, `VideoInfo` dataclasses. |
| (none — new code) | `src/yt_digest/__init__.py` | NEW. Public exports. |
| (none — new code) | `pyproject.toml` | NEW. Packaging metadata. |
| (none — new code) | `LICENSE` | NEW. MIT. |
| `backend/tests/*` | `tests/*` | Discard. Write new tests for the library. |

---

## What gets dropped entirely (not in the library)

These are app concerns, not library concerns. They are **not** migrated. They are **not** adapted. They are **left in the source** and forgotten by this project.

- All FastAPI routes (`backend/app/api/v1/`).
- All Pydantic HTTP schemas (`backend/app/schemas/`).
- All SQLAlchemy ORM models (`backend/app/models/`).
- The auth module (`backend/app/core/security.py`, `backend/app/core/deps.py`).
- The rate limiter (`backend/app/core/limiter.py`).
- The quota module (`backend/app/core/quota.py`).
- The seed/admin module (`backend/app/core/seeds.py`).
- The Redis client (`backend/app/core/redis.py`).
- The middleware (`backend/app/middleware/`).
- The database setup (`backend/app/core/database.py`).
- Alembic migrations (`backend/alembic/`).
- The ARQ worker harness in `backend/app/tasks/summarize.py` (the `on_startup`, `on_shutdown`, `WorkerSettings` class).
- The benchmark script (`backend/app/scripts/benchmark.py`) — interesting but not v0.1.0 scope.
- The frontend (`frontend/`).
- The design language spec (`DESIGN.md` at repo root).
- The source's README, ARCHITECTURE.md, docker-compose.yml, Dockerfile.
- The source's tests (`backend/tests/`).

None of this is in the library's scope. The library has zero server dependencies, zero database, zero auth, zero rate limiting, zero quota management. It is a single async function and its supporting types.

---

## What gets renamed or repackaged

- `app.core.config.settings` → package-owned `Settings` class with `YT_DIGEST_` env prefix.
- The constants `AUDIO_DIR` and `TRANSCRIPTS_DIR` (in source) → `Settings.audio_cache_dir` and `Settings.transcript_cache_dir` (Path objects, defaults to `~/.cache/yt-digest/...`).
- The LLM system prompt's branding "You are summarizer, a professional video summarization engine" → neutral "You are a video summarization engine. Create a thorough, well-structured summary of the video transcript below." (Drop the product name.)
- The async-executor pattern: `asyncio.get_event_loop().run_in_executor(None, sync_fn)` → `asyncio.get_running_loop().run_in_executor(None, sync_fn)`. (Modernize the deprecation; do not propagate the older pattern.)

---

## What gets added (new code)

- `_errors.py` — exception hierarchy. See [`ARCHITECTURE.md`](ARCHITECTURE.md) for the class list.
- `_types.py` — `DigestResult` and `VideoInfo` dataclasses. See [`ARCHITECTURE.md`](ARCHITECTURE.md) for field definitions.
- `_settings.py` — package-owned `Settings` (pydantic-settings). See [`ARCHITECTURE.md`](ARCHITECTURE.md) for the field list.
- `__init__.py` — public exports. See [`API_DESIGN.md`](API_DESIGN.md) for the `__all__` list.
- `pyproject.toml` — packaging metadata. See below.
- `LICENSE` — MIT.
- `CHANGELOG.md` — Keep a Changelog format.

---

## Line-by-line extraction notes

### `_downloader.py` (source: `services/downloader.py`, 69 lines)

**Keep as-is:**
- `_hash_url()` function — SHA-256 truncation to 16 hex chars.
- `_ytdl_opts()` factory — yt-dlp options dict, with the cookies file conditionally added.
- `download_audio()` async function — the entire body, including the `run_in_executor` wrapping, the ffmpeg WAV conversion fallback, and the "use original format if conversion fails" warning.

**Change:**
- Drop the `from app.core.config import settings` import.
- Replace `AUDIO_DIR = settings.audio_dir` with a parameter: `download_audio(url, *, audio_cache_dir: Path, cookies_file: str | None = None, skip_ssl_verify: bool = False) -> str`.
- Replace `settings.debug` reference in `_ytdl_opts()` with the `skip_ssl_verify` parameter.
- Replace `settings.cookies_file` with the `cookies_file` parameter.
- Modernize `asyncio.get_event_loop().run_in_executor(...)` → `asyncio.get_running_loop().run_in_executor(...)`.
- The function returns a `str` path to the WAV file. Same as source.

**Module-level logger:** `logger = logging.getLogger("yt_digest")`.

### `_transcriber.py` (source: `services/transcriber.py`, 98 lines)

**Keep as-is:**
- `_hash_url()` function — actually, drop this. The audio path's stem is already the hash; the cache key should be the audio path's stem, not re-hash the URL. (The source re-hashes because it has its own cache; the library uses the audio file path as the implicit cache key.)
- `_resolve_device()` function — auto-detect CUDA, fall back to CPU.
- `load_model()` function — with the CUDA→CPU runtime fallback. The RuntimeError pattern matching (`"CUDA"`, `"libcublas"`, `"not found"`, `"cannot be loaded"`) stays verbatim.
- `transcribe_audio()` async function — the entire body, including the in-memory LRU cache, the `run_in_executor` wrapping, and the on-disk transcript file write.

**Change:**
- Drop the `from app.core.config import settings` import.
- Replace module-level `_model`, `_device`, `_cache`, `_MAX_CACHE_SIZE` with the same globals (these are fine — process-local cache is correct).
- Replace `TRANSCRIPTS_DIR = Path(settings.transcripts_dir)` with a parameter or module-level constant computed from `Settings.transcript_cache_dir`.
- Replace `settings.whisper_model`, `settings.whisper_device`, `settings.whisper_compute_type`, `settings.transcript_cache_ttl` references with function arguments.
- Function signature: `transcribe_audio(audio_path: str, *, whisper_model: str, device: str | None = None, compute_type: str | None = None, transcript_cache_dir: Path, transcript_cache_ttl: int) -> str`.
- Modernize `asyncio.get_event_loop()` → `asyncio.get_running_loop()`.
- The function returns a `str` (the transcript text). Same as source.

**Module-level logger:** `logger = logging.getLogger("yt_digest")`.

### `_video_info.py` (source: `services/video_info.py`, 58 lines)

**Keep as-is:**
- `_ytdl_opts()` factory.
- `_extract_links()` function — line-level URL extraction from description.
- `get_video_info()` async function.

**Change:**
- Drop the `from app.core.config import settings` import.
- Replace `settings.cookies_file` reference with a parameter: `get_video_info(url, *, cookies_file: str | None = None, skip_ssl_verify: bool = False) -> dict`.
- The function returns a `dict` (the source's shape). The pipeline in `_pipeline.py` will convert this dict into a `VideoInfo` dataclass.
- Modernize `asyncio.get_event_loop()` → `asyncio.get_running_loop()`.

**Module-level logger:** `logger = logging.getLogger("yt_digest")`.

### `_llm.py` (source: `services/llm.py`, 161 lines)

**Keep as-is:**
- The LMStudio + Ollama auto-detection logic in `check_provider()` — probes LMStudio first, then Ollama, with 5-minute cache.
- The shared `aiohttp.ClientSession` pattern in `_get_session()`.
- The OpenAI-compatible API call pattern in `_call_api()` — works for both LMStudio and Ollama (Ollama's response shape is also handled).
- `summarize_short()` — 2–3 sentence condensation.

**Drop:**
- `QA_SYSTEM` prompt and `ask_question()` function. The library does not expose Q&A in v0.1.0.
- The `SUMMARIZE_SYSTEM` prompt's branding: change "You are summarizer, a professional video summarization engine" → "You are a video summarization engine". Keep the rest of the prompt structure (markdown sections, rules).
- `MAX_TRANSCRIPT_CHARS = 15_000` — make it a module-level constant (it already is), but document that it's intentional and the LLM call will truncate silently.

**Change:**
- Drop the `from app.core.config import settings` import.
- Replace settings references (`settings.llm_provider`, `settings.lmstudio_url`, `settings.lmstudio_model`, `settings.ollama_url`, `settings.ollama_model`, `settings.llm_timeout`, `settings.llm_max_tokens`) with function arguments.
- Function signature: `summarize(transcript: str, *, llm_provider: str, lmstudio_url: str, lmstudio_model: str, ollama_url: str, ollama_model: str, llm_timeout: int, llm_max_tokens: int) -> str`.
- Same shape for `summarize_short()` and `check_provider()`.

**Module-level logger:** `logger = logging.getLogger("yt_digest")`.

### `_pipeline.py` (source: `tasks/summarize.py`, 189 lines)

**Keep as-is:**
- `_extract_video_id()` — regex extraction of the 11-char video ID.
- The `summarize_pipeline()` function body, **minus** all DB code.
- The parallel LLM + video_info pattern using `asyncio.create_task()`.
- The timings dict pattern.
- The URL hash computation (16-char SHA-256).

**Drop:**
- The `on_startup()` and `on_shutdown()` async functions (ARQ worker lifecycle).
- The `WorkerSettings` class (ARQ configuration).
- All `from app.models.summary import Summary` etc. imports.
- All `from app.core.database import AsyncSessionLocal` imports.
- All `await db.execute(...)`, `db.add(...)`, `await db.commit()` calls.
- The `if cached:` DB lookup block — replaced with file-based cache check.
- The `if user_id:` UsageLog insertion.
- The `if video_id: db.add(TranscriptionCache(...))` — replaced with file-based transcript cache write.

**Change:**
- Rename `summarize_pipeline()` to `digest()` and move it to `__init__.py` via import. (Or keep it in `_pipeline.py` and re-export.) Recommend: keep `digest()` in `_pipeline.py` and re-export from `__init__.py`.
- Function signature: `async def digest(url: str, *, llm_provider: str = "auto", whisper_model: str = "tiny", device: str = "auto", include_short_summary: bool = False, cookies_file: str | None = None, config: Settings | None = None) -> DigestResult`.
- Inside the function:
  - Build `Settings` from `config` argument or environment.
  - Validate URL is YouTube (`InvalidURLError` if not).
  - Compute url_hash.
  - Check audio cache; if hit, skip download.
  - Call `download_audio(...)` from `_downloader`.
  - Check transcript file cache; if hit, skip transcription.
  - Else call `transcribe_audio(...)` from `_transcriber`.
  - Delete the audio file (same as source: `Path(audio_path).unlink(missing_ok=True)`).
  - Run `summarize()` and `get_video_info()` in parallel via `asyncio.create_task()`.
  - If `include_short_summary=True`, run `summarize_short()` after `summarize()`.
  - Build `DigestResult(...)` and return.

**Module-level logger:** `logger = logging.getLogger("yt_digest")`.

### `_settings.py` (new file)

See [`ARCHITECTURE.md`](ARCHITECTURE.md) for the full type definition. Mirror the source's `core/config.py` but scoped to library use (no DB, no auth, no rate limit, no quota, no seed users).

### `_errors.py` (new file)

See [`ARCHITECTURE.md`](ARCHITECTURE.md) for the exception hierarchy. Six classes total: `YtDigestError` (base), `InvalidURLError`, `DownloadError`, `TranscriptionError`, `LLMError`, `ConfigurationError`.

### `_types.py` (new file)

See [`ARCHITECTURE.md`](ARCHITECTURE.md) and [`API_DESIGN.md`](API_DESIGN.md) for the dataclass definitions. Two classes: `DigestResult`, `VideoInfo`. Both `frozen=True`.

### `__init__.py` (new file)

See [`API_DESIGN.md`](API_DESIGN.md) for the public exports. Eleven names: `digest`, `DigestResult`, `VideoInfo`, `Settings`, `YtDigestError`, `DownloadError`, `TranscriptionError`, `LLMError`, `ConfigurationError`, `InvalidURLError`, plus `__version__`.

---

## What is NOT in the source but needs to be invented

These are small but real additions. They are not in the source app, but they are needed for the library to be a library:

- **URL validation.** The source has a `summarize` endpoint that validates the URL against a YouTube domain allowlist (in `api/v1/summarize.py`). The library needs a similar check, but without the FastAPI context. Add a `_is_youtube_url(url: str) -> bool` helper in `_pipeline.py` or `_validation.py` (a new internal module). Raises `InvalidURLError` if not.
- **Settings construction from environment.** The source's `Settings` is a global singleton. The library should construct a `Settings` per `digest()` call (or accept one as a `config` argument). Add a small helper: `_build_settings(config: Settings | None) -> Settings` that returns `config` if not None, else `Settings()`.
- **Cache directory creation.** The source's `audio_dir` and `transcripts_dir` are project-relative and the worker creates them in `on_startup`. The library needs to create its cache directories lazily on first use. Add `audio_cache_dir.mkdir(parents=True, exist_ok=True)` and `transcript_cache_dir.mkdir(parents=True, exist_ok=True)` in the appropriate functions.

These are all small. Don't over-engineer them.

---

## `pyproject.toml` template

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "yt-digest"
version = "0.1.0"
description = "Async YouTube video summarization pipeline. Local-first (LMStudio/Ollama), no OpenAI key required."
readme = "README.md"
license = { file = "LICENSE" }
requires-python = ">=3.11"
authors = [
    { name = "Maintainer Name" },
]
keywords = ["youtube", "transcription", "summarization", "whisper", "llm", "asr", "ai"]
classifiers = [
    "Development Status :: 3 - Alpha",
    "Intended Audience :: Developers",
    "License :: OSI Approved :: MIT License",
    "Programming Language :: Python :: 3",
    "Programming Language :: Python :: 3.11",
    "Programming Language :: Python :: 3.12",
    "Topic :: Multimedia :: Video",
    "Topic :: Text Processing :: Linguistic",
]
dependencies = [
    "yt-dlp>=2024.0",
    "faster-whisper>=1.0",
    "aiohttp>=3.9",
    "pydantic>=2.0",
    "pydantic-settings>=2.0",
    "ffmpeg-python>=0.2",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0",
    "pytest-asyncio>=0.23",
    "httpx>=0.27",
]

[project.urls]
Homepage = "https://github.com/USER/yt-digest"
Issues = "https://github.com/USER/yt-digest/issues"

[tool.hatch.build.targets.wheel]
packages = ["src/yt_digest"]
```

Note: the maintainer should fill in their GitHub username in `[project.urls]` and `authors`.

---

## Verification checklist after migration

Before declaring the migration done, verify each item:

- [ ] All 6 source files (`downloader`, `transcriber`, `video_info`, `llm`, pipeline portion of `summarize`) have been ported.
- [ ] No `from app.*` imports remain in the extracted code.
- [ ] No `app.core.config.settings` references remain.
- [ ] `asyncio.get_event_loop()` has been replaced with `asyncio.get_running_loop()` everywhere.
- [ ] The exception hierarchy is in `_errors.py` and matches `ARCHITECTURE.md`.
- [ ] The dataclasses are in `_types.py` and match `ARCHITECTURE.md`.
- [ ] The `Settings` class is in `_settings.py` and matches `ARCHITECTURE.md`.
- [ ] `__init__.py` exports exactly the 11 names listed in `API_DESIGN.md`.
- [ ] `digest()` is callable: `from yt_digest import digest; import asyncio; asyncio.run(digest("https://youtu.be/..."))`.
- [ ] All raised exceptions are subclasses of `YtDigestError`.
- [ ] Logger names are `yt_digest`, not `app.services.*`.
- [ ] The function returns a `DigestResult`, not a `dict`.

If any of these fail, fix it before moving on to tests.
