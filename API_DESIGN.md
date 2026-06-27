# API Design — yt-digest v0.1.0

The public surface is **one function, two result types, one configuration class, and six exception types**. That is the entire public API. Everything else is internal.

This file is **frozen for the 0.x line**. Per PRINCIPLES.md Rule 4, the elements below may be *added to* (new optional parameters, new fields with defaults, new exception subclasses) but not changed incompatibly until 1.0.

---

## The function

```python
async def digest(
    url: str,
    *,
    llm_provider: Literal["auto", "lmstudio", "ollama"] = "auto",
    whisper_model: Literal["tiny", "base", "small", "medium", "large-v3"] = "tiny",
    device: Literal["auto", "cpu", "cuda"] = "auto",
    include_short_summary: bool = False,
    cookies_file: str | None = None,
    config: Settings | None = None,
) -> DigestResult: ...
```

### Parameters

| Name | Type | Default | Description |
|---|---|---|---|
| `url` | `str` | (required) | YouTube URL in any format `yt-dlp` accepts: `youtube.com/watch?v=...`, `youtu.be/...`, `youtube.com/shorts/...`, `youtube.com/embed/...`. |
| `llm_provider` | `Literal["auto", "lmstudio", "ollama"]` | `"auto"` | Which LLM backend. `"auto"` probes LMStudio first, then Ollama, matching the source app's behavior. |
| `whisper_model` | `Literal["tiny", "base", "small", "medium", "large-v3"]` | `"tiny"` | Whisper model size. `"tiny"` (39M params) is fast and good for clear YouTube audio. Larger models give better accuracy at the cost of speed and memory. |
| `device` | `Literal["auto", "cpu", "cuda"]` | `"auto"` | Compute device for Whisper. `"auto"` detects CUDA and falls back to CPU; `"cpu"`/`"cuda"` to force. |
| `include_short_summary` | `bool` | `False` | If `True`, runs a second LLM call to produce a 2–3 sentence "short version" of the summary. |
| `cookies_file` | `str \| None` | `None` | Path to a `yt-dlp` cookies file (for age-restricted, member-only, or region-locked content). |
| `config` | `Settings \| None` | `None` | Optional `Settings` instance. If `None`, builds one from environment variables (`YT_DIGEST_*`) plus defaults. |

### Returns

A `DigestResult`. See below.

### Raises

| Exception | When |
|---|---|
| `InvalidURLError` | `url` is not a YouTube URL. |
| `DownloadError` | `yt-dlp` failed or returned no audio. |
| `TranscriptionError` | `faster-whisper` failed or the model could not be loaded. |
| `LLMError` | LLM provider is unreachable or returned an error. |
| `YtDigestError` | Base class — catches any library error. |

The function raises the **most specific** subclass. Users can catch `YtDigestError` to handle any library error in one `except` block, or catch a specific subclass for fine-grained handling.

---

## Result types

### `DigestResult`

```python
@dataclass(frozen=True)
class DigestResult:
    transcript: str
    summary: str
    short_summary: str | None
    video_info: VideoInfo
    timings: dict[str, float]
    cached: bool
```

| Field | Type | Description |
|---|---|---|
| `transcript` | `str` | Full transcript text from Whisper. |
| `summary` | `str` | Markdown-formatted summary. Sections: `## Overview`, `## Key Points`, `## Details & Context`. |
| `short_summary` | `str \| None` | 2–3 sentence condensation. `None` if `include_short_summary=False`. |
| `video_info` | `VideoInfo` | Metadata extracted from the YouTube page. |
| `timings` | `dict[str, float]` | Per-stage timings in seconds. Keys: `download`, `transcribe`, `llm_summarize`, `video_info`, `total`. May include `llm_shorten` if `include_short_summary=True`. |
| `cached` | `bool` | `True` if any cache layer (audio, transcript, in-memory) short-circuited work. |

### `VideoInfo`

```python
@dataclass(frozen=True)
class VideoInfo:
    title: str
    description: str
    url: str
    thumbnail: str
    links: list[str]
```

| Field | Type | Description |
|---|---|---|
| `title` | `str` | Video title. |
| `description` | `str` | Video description. May be empty string. |
| `url` | `str` | Canonical YouTube URL. |
| `thumbnail` | `str` | Thumbnail URL (usually `https://i.ytimg.com/...`). May be empty string. |
| `links` | `list[str]` | URLs extracted from the description (one per line, line-level match). Empty list if no URLs found. |

Both dataclasses are `frozen=True`. They have no methods. They are pure data.

---

## Configuration

### `Settings`

```python
class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="YT_DIGEST_", ...)

    # Whisper
    whisper_model: Literal[...] = "tiny"
    whisper_device: Literal["auto", "cpu", "cuda"] = "auto"
    whisper_compute_type: Literal[...] = "auto"

    # LLM
    llm_provider: Literal["auto", "lmstudio", "ollama"] = "auto"
    lmstudio_url: str = "http://127.0.0.1:1234"
    lmstudio_model: str = "qwen3.5-2b"
    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"
    llm_timeout: int = 120
    llm_max_tokens: int = 800

    # yt-dlp
    cookies_file: str | None = None
    skip_ssl_verify: bool = False

    # Caching
    audio_cache_dir: Path = Path.home() / ".cache" / "yt-digest" / "audio"
    transcript_cache_dir: Path = Path.home() / ".cache" / "yt-digest" / "transcripts"
    transcript_cache_ttl: int = 86400

    # Logging
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
```

See [`ARCHITECTURE.md`](ARCHITECTURE.md) for the full type and the env-var prefix scheme.

---

## Usage examples

### Minimal — happy path

```python
import asyncio
from yt_digest import digest

async def main():
    result = await digest("https://youtu.be/dQw4w9WgXcQ")
    print(result.video_info.title)
    print(result.summary)

asyncio.run(main())
```

### With options

```python
result = await digest(
    "https://youtu.be/...",
    whisper_model="base",
    include_short_summary=True,
    device="cuda",
)
print(result.short_summary)
```

### With custom Settings

```python
from yt_digest import digest, Settings

config = Settings(
    lmstudio_url="http://gpu-box:1234",
    whisper_model="small",
    llm_provider="lmstudio",
)
result = await digest("https://youtu.be/...", config=config)
```

### Error handling — catch by base class

```python
from yt_digest import digest, YtDigestError

try:
    result = await digest(url)
except YtDigestError as e:
    print(f"Something went wrong: {e}")
```

### Error handling — catch by specific class

```python
from yt_digest import digest, DownloadError, TranscriptionError, LLMError

try:
    result = await digest(url)
except DownloadError as e:
    print(f"Audio download failed: {e}")
except TranscriptionError as e:
    print(f"Transcription failed: {e}")
except LLMError as e:
    print(f"LLM call failed: {e}")
```

### Configure via environment

```bash
export YT_DIGEST_WHISPER_MODEL=base
export YT_DIGEST_LMSTUDIO_URL=http://gpu-box:1234
export YT_DIGEST_LMSTUDIO_MODEL=qwen2.5-7b
```

```python
import asyncio
from yt_digest import digest

async def main():
    result = await digest("https://youtu.be/...")  # picks up env vars
    print(result.summary)

asyncio.run(main())
```

---

## What is NOT in the public API (v0.1.0)

The following are **internal** and may change without notice. Do not import them. Do not depend on them.

- `yt_digest._downloader.download_audio`
- `yt_digest._transcriber.transcribe_audio`, `load_model`
- `yt_digest._llm.summarize`, `ask_question`, `summarize_short`
- `yt_digest._video_info.get_video_info`
- `yt_digest._pipeline` (the module itself)
- `yt_digest._settings` (the module — only `Settings` is public)
- `yt_digest._types` (the module — only the dataclasses are public)
- `yt_digest._errors` (the module — only the exception classes are public)

The underscore prefix is the convention that says "internal." If you need one of these stages standalone, fork the package or use `yt-dlp` / `faster-whisper` / `aiohttp` directly. Standalone stage exports are **deferred to v0.2.0**, after we've validated that the integrated pipeline is the right primary use case.

**Q&A follow-up questions** are also not in v0.1.0. The source app has a `QA_SYSTEM` prompt and a `/qa` endpoint, but the library does not expose a `ask()` function. This is a deliberate v0.2 candidate — file an issue if you want it.

---

## Versioning the API

The `digest()` signature, `DigestResult` fields, `VideoInfo` fields, `Settings` fields, and exception class hierarchy are **frozen at v0.1.0 release**. They will not change incompatibly in 0.x.

What may change in 0.x:
- New optional parameters to `digest()` (with defaults).
- New fields on `DigestResult` / `VideoInfo` / `Settings` (with defaults).
- New exception subclasses.
- New env vars.
- Performance improvements.
- Bug fixes.

What requires a major version bump (1.0):
- Removing or renaming a public name.
- Changing a parameter from optional to required.
- Changing a field's type.
- Changing the meaning of an existing parameter or field.

This is the social contract with users. Hold to it.
