# Scope — yt-digest v0.1.0

The single most important doc. **Read this before every "should I add this?" question.** When the Coding-LLM suggests something not on the "In" list, the answer is **no** — file an issue, defer to v0.2.0, or explicitly reject.

---

## ✅ In v0.1.0

### Functional features

- [x] `digest()` async function — the public entry point. **The only public function.**
- [x] YouTube URL support (any format `yt-dlp` accepts: `youtube.com/watch?v=...`, `youtu.be/...`, `youtube.com/shorts/...`, `youtube.com/embed/...`).
- [x] URL validation — non-YouTube URLs raise `InvalidURLError`.
- [x] Audio download via `yt-dlp` (with cookies file support).
- [x] WAV conversion via `ffmpeg-python` (with fallback to original format if ffmpeg fails).
- [x] Hash-based audio file cache (settings-controlled directory).
- [x] Transcription via `faster-whisper` with CUDA → CPU auto-detection and runtime fallback.
- [x] File-based transcript cache (settings-controlled directory, 24h TTL default).
- [x] In-memory transcript LRU cache (max 128 entries, process-local).
- [x] LLM summarization via LMStudio (OpenAI-compatible API).
- [x] LLM summarization via Ollama.
- [x] Auto-detect LLM provider — probe LMStudio first, then Ollama.
- [x] Video metadata extraction (title, description, thumbnail, links from description).
- [x] Optional `short_summary` (2–3 sentence condensation, second LLM call).
- [x] Per-stage timing measurements returned in `DigestResult.timings`.
- [x] Parallel execution of LLM call and video info extraction via `asyncio.create_task()`.

### Configuration

- [x] `Settings` class (pydantic-settings) with `YT_DIGEST_` env prefix.
- [x] Configurable Whisper model, device, compute type.
- [x] Configurable LLM provider, URLs, model names, timeout, max tokens.
- [x] Configurable cache directories and TTL.
- [x] Configurable log level.

### Public API surface

- [x] `digest()` function with 7 parameters (1 required, 6 optional).
- [x] `DigestResult` dataclass (frozen).
- [x] `VideoInfo` dataclass (frozen).
- [x] `Settings` class.
- [x] 6 exception classes: `YtDigestError`, `InvalidURLError`, `DownloadError`, `TranscriptionError`, `LLMError`, `ConfigurationError`.

### Quality / packaging

- [x] MIT license.
- [x] Type hints on all public functions, methods, and dataclass fields.
- [x] Docstrings on all public functions (Google or NumPy style — pick one, be consistent).
- [x] `pyproject.toml` with proper metadata (classifiers, URLs, deps).
- [x] `README.md` with: one-paragraph description, install command, 30-second quickstart, one real example, "why this exists" link, license.
- [x] `CHANGELOG.md` (Keep a Changelog format).
- [x] `src/` layout (not flat module).
- [x] One integration test (real YouTube URL, end-to-end with real LLM).
- [x] Two or three unit tests with mocks (downloader, transcriber, llm).
- [x] `conftest.py` with shared fixtures.
- [x] Python 3.11+ support.

### Source code properties

- [x] Logger name: `yt_digest` (not `app.services.*`).
- [x] No `from app.*` imports in the extracted code.
- [x] `asyncio.get_running_loop()` (not the deprecated `asyncio.get_event_loop()`).
- [x] Frozen dataclasses for result types.
- [x] All public exceptions inherit from `YtDigestError`.
- [x] No global mutable state outside the transcriber's in-memory cache and the LLM client session (process-local by design).

---

## ❌ Explicitly OUT of v0.1.0 (deferred or never)

### Deferred to v0.2.0 (might be added later, but NOT in v0.1.0)

- OpenAI provider support.
- Anthropic provider support.
- Google Gemini provider support.
- Any cloud LLM provider.
- Q&A follow-up questions (`ask_question` function).
- Async streaming LLM responses.
- Standalone exports of individual pipeline stages (`download_audio`, `transcribe_audio`, `summarize`, `get_video_info` as public).
- Custom LLM prompts (user-provided system prompt).
- Custom output schema (returning JSON instead of markdown).
- Pluggable caching backends (Redis, S3, SQLite).
- Structured logging configuration (structlog, loguru, etc.).
- Retry / circuit-breaker policies.
- A `summarize_batch()` function for processing multiple URLs.
- Persistent transcript cache across processes (e.g., SQLite-backed).
- A way to cancel an in-progress `digest()` call.
- Progress callbacks (e.g., `on_download_complete`, `on_transcription_complete`).
- Internationalization / i18n.
- `py.typed` marker (deferred to v0.2 — let's see if anyone needs it).

### Explicitly never (or 1.0+ at the earliest)

- A web UI / SaaS.
- A CLI tool / `__main__.py` entry point.
- A multi-tenant / auth / billing system.
- A database layer.
- A "knowledge graph" / "second brain" / "study platform" feature.
- A "summarize a YouTube channel" / "weekly digest" feature.
- Podcast / non-YouTube URL support (yt-dlp supports them, but the library is opinionated about YouTube).
- A docs site beyond a good README.
- Async streaming responses.
- Webhook / push notification integrations.
- Video thumbnail / frame extraction.
- Speaker diarization (who-said-what).
- Translation of transcripts to other languages.
- Sentiment analysis, topic modeling, or any other "AI" feature beyond summarization.
- Integration with vector databases (Pinecone, Weaviate, etc.).
- Auto-upload to Notion, Obsidian, etc.
- Browser extension companion.
- VS Code extension companion.

---

## Decision flow — "should I add this feature?"

When a feature is suggested, walk this tree:

```
Is the feature in the "In v0.1.0" list above?
├── YES → implement
└── NO
    │
    Is it in the "Deferred to v0.2.0" list above?
    ├── YES → file an issue with the "v0.2.0 candidate" label, do not implement
    └── NO
        │
        Is it in the "Explicitly never" list above?
        ├── YES → say no, link to this file
        └── NO
            │
            Run the PRINCIPLES.md decision rules:
            1. Is it in the source app's pipeline today? → If no, cut.
            2. Is it local-first compatible? → If no, cut.
            3. Is it async-compatible? → If no, cut.
            4. Would removing it make the library materially less useful? → If no, cut.
            5. Did the Coding-LLM suggest it during feature creep? → If yes, no.
            │
            └── If all 5 pass, ask the maintainer. Wait for explicit "yes." Do not act on assumption.
```

The default answer is always **no**. The burden of proof is on adding, not removing.

---

## What "small enough to add anyway" looks like

Sometimes a feature is so small it seems wasteful to defer. Resist that framing. Examples of things that are NOT small enough:

- "Just add OpenAI as a 4th provider, it's only 30 lines." → No, deferred.
- "Just expose `download_audio` publicly, it's already a function." → No, deferred.
- "Just add a `verbose` parameter for progress logging." → No, use stdlib `logging`.
- "Just add a `timeout` parameter to `digest()`." → Already covered by `Settings.llm_timeout`.
- "Just add a `language` parameter for non-English videos." → No, deferred (Whisper auto-detects anyway).
- "Just add a `cookies_file` parameter to `digest()`." → Already there. See API_DESIGN.md.
- "Just add type hints to internal functions." → Yes, this is fine, do it.

When in doubt: the answer is no. The library is at v0.1.0, not 1.0. There's plenty of time for v0.2.0.

---

## v0.2.0 candidates (the parking lot)

If and when the maintainer decides to start v0.2.0, these are the highest-priority candidates, **in this order**:

1. **OpenAI provider support** — most-requested feature based on industry demand.
2. **Standalone stage exports** (`download_audio`, `transcribe_audio`, `summarize` as public).
3. **Q&A follow-up questions** (`ask()` function).
4. **Progress callbacks** for long-running pipelines.
5. **Custom LLM prompts** (user-provided system prompt).
6. **`py.typed` marker** for downstream type-checking.

Everything else stays parked until these ship and get real users.

---

## The "this is the only doc that matters" rule

If forced to choose between reading this file and reading every other file in this directory, **read this one**. It is the single source of truth for what v0.1.0 is and is not. Every other doc references back to it.

If a conflict arises between this file and any other file, **this file wins**. Update the other file to match.
