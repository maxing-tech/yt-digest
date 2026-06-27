# Changelog

All notable changes to yt-digest will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] — 2026-06-27

### Added
- `digest()` async function — the single public entry point
- `DigestResult` dataclass — transcript, summary, short_summary, video_info, timings, cached
- `VideoInfo` dataclass — title, description, url, thumbnail, links
- `Settings` class — pydantic-settings with `YT_DIGEST_` env prefix
- Exception hierarchy: `YtDigestError`, `InvalidURLError`, `DownloadError`, `TranscriptionError`, `LLMError`, `ConfigurationError`
- YouTube URL validation (domain allowlist, scheme check, localhost blocking)
- Audio download via yt-dlp with WAV conversion (ffmpeg)
- SHA-256 hash-based audio file caching
- Transcription via faster-whisper with CUDA→CPU auto-detection and runtime fallback
- File-based transcript cache (configurable TTL, default 24h)
- In-memory transcript LRU cache (max 128 entries)
- LLM summarization via LMStudio (OpenAI-compatible API)
- LLM summarization via Ollama
- Auto-detect LLM provider (probe LMStudio first, fall back to Ollama)
- Video metadata extraction (title, description, thumbnail, links)
- Optional short_summary (2-3 sentence condensation)
- Per-stage timing measurements
- Parallel LLM + video_info execution via asyncio.create_task()
- 28 tests (22 unit + 6 integration)
