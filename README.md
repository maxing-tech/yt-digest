# yt-digest - local youtube video summarizer

Paste a YouTube URL. Get back a transcript, **a structured summary**, and video metadata.
**All local. No API keys.**

```python
from yt_digest import digest

result = await digest("https://youtu.be/dQw4w9WgXcQ")
print(result.summary)
```

## Why

I built a full YouTube summarizer SaaS. Auth, billing, rate limiting, the works. I use it everyday for myself, to save time on research and news.
But the market is saturated enough of these tools, so i wont bother publishing it.

Instead of making a subscription-model, I extracted the core pipeline into this library. A small Pipeline: yt-dlp, faster-whisper, and a local LLM — packaged as a single async function.

If you're building something that touches YouTube video content — a podcast tool, a lecture-note app, a research assistant — this saves you from reimplementing those tools together yourself.

## What makes it different

**Local-first by default.** It talks to LMStudio or Ollama. No OpenAI bill. No sending transcripts to a third party an **no Big-Tech**

**It's one function.** `digest()`. That's the public API.

**It's async.** Built for modern Python. All blocking work (download, transcription) runs in a thread executor.

## Quickstart

You need three things running:

- **Python 3.11+**
- **ffmpeg** on your PATH
- **LMStudio** or **Ollama** with a model loaded

```bash
pip install yt-digest
```

```python
import asyncio
from yt_digest import digest

async def main():
    result = await digest("https://www.youtube.com/watch?v=dQw4w9WgXcQ")

    print(result.video_info.title)
    print()
    print(result.summary)

    if result.short_summary:
        print()
        print(result.short_summary)

asyncio.run(main())
```

That's it. Audio downloads, transcription happens, LLM generates a structured summary, video metadata gets fetched. Everything comes back in one `DigestResult`.

## What you get back

`DigestResult` has six fields:

| Field | Type | What |
|---|---|---|
| `transcript` | `str` | Full text from Whisper |
| `summary` | `str` | Markdown with ## Overview, ## Key Points, ## Details & Context |
| `short_summary` | `str \| None` | 2-3 sentence version (opt-in) |
| `video_info` | `VideoInfo` | Title, description, thumbnail URL, links from description |
| `timings` | `dict[str, float]` | Per-stage seconds: download, transcribe, llm_summarize, video_info, total |
| `cached` | `bool` | True if any cache layer short-circuited work |

## Configuration

Everything is configurable through environment variables with the `YT_DIGEST_` prefix, or by passing a `Settings` object:

```python
from yt_digest import digest, Settings

config = Settings(
    lmstudio_url="http://gpu-box:1234",
    whisper_model="base",
    llm_provider="lmstudio",
)
result = await digest("https://youtu.be/...", config=config)
```

Key env vars:

| Variable | Default | What |
|---|---|---|
| `YT_DIGEST_LMSTUDIO_URL` | `http://127.0.0.1:1234` | LMStudio address |
| `YT_DIGEST_LMSTUDIO_MODEL` | `qwen3.5-2b` | Model name (small model is more than enough)|
| `YT_DIGEST_OLLAMA_URL` | `http://localhost:11434` | Ollama address |
| `YT_DIGEST_OLLAMA_MODEL` | `llama3.2` | Model name |
| `YT_DIGEST_LLM_PROVIDER` | `auto` | `lmstudio`, `ollama`, or `auto` (probes both) |
| `YT_DIGEST_WHISPER_MODEL` | `tiny` | `tiny`, `base`, `small`, `medium`, `large-v3` | tiny is good enough for most |
| `YT_DIGEST_WHISPER_DEVICE` | `auto` | `cpu`, `cuda`, or `auto` | i recommend cuda if you have a nvidia gpu |
| `YT_DIGEST_LLM_MAX_TOKENS` | `800` | Max tokens for summary (should be enough) |

## Error handling

Six exception types, all inheriting from `YtDigestError`:

```python
from yt_digest import digest, YtDigestError, InvalidURLError, DownloadError

try:
    result = await digest(url)
except InvalidURLError:
    print("That's not a YouTube URL")
except DownloadError:
    print("Couldn't download the audio")
except YtDigestError as e:
    print(f"Something went wrong: {e}")
```

## Caching

Three layers, automatic:

1. **Audio files** — cached on disk forever. Delete the file to re-download.
2. **Transcripts** — cached on disk for 24 hours (configurable).
3. **In-memory** — last 128 transcripts kept in a process-local LRU.

Cache dirs default to `~/.cache/yt-digest/`. Everything is keyed by a SHA-256 hash of the URL.

## What this isn't

- Not a CLI tool.
- Not a SaaS.
- Not a YouTube downloader (use `yt-dlp` directly).
- Not a transcript-only library (use `youtube-transcript` for that).
- Not a "knowledge graph" or "second brain."

It's the "glue" between those concerns, packaged as a stable, minimal dependency.

## Requirements

- Python 3.11+
- LMStudio or Ollama
- ffmpeg
- GPU optional (faster-whisper auto-detects CUDA, falls back to CPU)

## License

MIT. See [LICENSE](LICENSE).

## I'd love to know

If you use this — in a project, a script, a prototype, anything — I'd genuinely like to hear about it. Open an issue, send an email, whatever. A single "hey, I used yt-digest for..." makes my week.

No pressure. The library is here whether you tell me or not. But if it helped, I'd enjoy knowing.
