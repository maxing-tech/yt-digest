import asyncio
import hashlib
import logging
import re
import time
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

from ._downloader import download_audio
from ._errors import (
    YtDigestError,
    InvalidURLError,
    DownloadError,
    TranscriptionError,
    LLMError,
)
from ._llm import summarize as llm_summarize
from ._llm import summarize_short
from ._settings import Settings
from ._transcriber import load_model, transcribe_audio
from ._types import DigestResult, VideoInfo
from ._video_info import get_video_info

logger = logging.getLogger("yt_digest")

_ALLOWED_DOMAINS = {"youtube.com", "youtu.be", "www.youtube.com", "m.youtube.com"}
_VIDEO_ID_RE = re.compile(r"(?:v=|youtu\.be/)([\w-]{11})")


def _extract_video_id(url: str) -> str | None:
    m = _VIDEO_ID_RE.search(url)
    return m.group(1) if m else None


def _is_youtube_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
    except Exception:
        return False
    if parsed.scheme not in ("http", "https"):
        return False
    hostname = (parsed.hostname or "").lower()
    if not hostname:
        return False
    if hostname in ("localhost", "127.0.0.1", "0.0.0.0", "::1"):
        return False
    if hostname.endswith(".local"):
        return False
    for domain in _ALLOWED_DOMAINS:
        if hostname == domain or hostname.endswith("." + domain):
            return True
    return False


def _build_settings(config: Settings | None) -> Settings:
    return config if config is not None else Settings()


async def digest(
    url: str,
    *,
    llm_provider: Literal["auto", "lmstudio", "ollama"] = "auto",
    whisper_model: Literal["tiny", "base", "small", "medium", "large-v3"] = "tiny",
    device: Literal["auto", "cpu", "cuda"] = "auto",
    include_short_summary: bool = False,
    cookies_file: str | None = None,
    config: Settings | None = None,
) -> DigestResult:
    settings = _build_settings(config)

    # Override settings with explicit keyword arguments
    if llm_provider != "auto":
        settings.llm_provider = llm_provider
    if whisper_model != "tiny":
        settings.whisper_model = whisper_model
    if device != "auto":
        settings.whisper_device = device
    if cookies_file is not None:
        settings.cookies_file = cookies_file

    t0 = time.time()
    timings: dict[str, float] = {}
    cached = False

    # 1. Validate URL
    if not url.startswith(("http://", "https://")):
        raise InvalidURLError(f"invalid URL scheme: {url}")
    if not _is_youtube_url(url):
        raise InvalidURLError(f"not a supported YouTube URL: {url}")

    url_hash = hashlib.sha256(url.encode()).hexdigest()[:16]
    logger.info("digest started: %s", url_hash)

    # 2. Check / download audio
    audio_cache_path = settings.audio_cache_dir / f"{url_hash}.wav"
    t_dl = time.time()
    try:
        audio_path = await download_audio(
            url,
            audio_cache_dir=settings.audio_cache_dir,
            cookies_file=settings.cookies_file,
            skip_ssl_verify=settings.skip_ssl_verify,
        )
    except Exception as exc:
        raise DownloadError(f"audio download failed: {exc}") from exc
    timings["download"] = round(time.time() - t_dl, 2)

    if Path(audio_path) == audio_cache_path:
        cached = True

    # 3. Check / run transcription
    transcript = None
    transcript_file = settings.transcript_cache_dir / f"{url_hash}.txt"

    # Check in-memory cache first (handled inside transcribe_audio)
    # Then check file cache
    if not cached:
        if transcript_file.exists():
            file_age = time.time() - transcript_file.stat().st_mtime
            if file_age < settings.transcript_cache_ttl:
                logger.info("transcript file cache hit: %s", url_hash)
                transcript = transcript_file.read_text()
                cached = True

    if transcript is None:
        # Ensure model is loaded
        try:
            load_model(
                settings.whisper_model,
                device=settings.whisper_device,
                compute_type=settings.whisper_compute_type,
            )
        except Exception as exc:
            raise TranscriptionError(f"whisper model load failed: {exc}") from exc

        t_tr = time.time()
        try:
            transcript = await transcribe_audio(
                audio_path,
                transcript_cache_dir=settings.transcript_cache_dir,
                transcript_cache_ttl=settings.transcript_cache_ttl,
            )
        except Exception as exc:
            raise TranscriptionError(f"transcription failed: {exc}") from exc
        timings["transcribe"] = round(time.time() - t_tr, 2)

        # Delete audio after transcription
        try:
            Path(audio_path).unlink(missing_ok=True)
        except Exception:
            pass

    # 4. Run LLM summarize and video info in parallel
    summary: str | None = None
    video_info_dict: dict = {}

    async def _run_llm():
        t = time.time()
        try:
            s = await llm_summarize(
                transcript,
                llm_provider=settings.llm_provider,
                lmstudio_url=settings.lmstudio_url,
                lmstudio_model=settings.lmstudio_model,
                ollama_url=settings.ollama_url,
                ollama_model=settings.ollama_model,
                llm_timeout=settings.llm_timeout,
                llm_max_tokens=settings.llm_max_tokens,
            )
            return s, round(time.time() - t, 2)
        except Exception as exc:
            raise LLMError(f"LLM summarization failed: {exc}") from exc

    async def _run_vi():
        t = time.time()
        try:
            v = await get_video_info(
                url,
                cookies_file=settings.cookies_file,
                skip_ssl_verify=settings.skip_ssl_verify,
            )
            return v, round(time.time() - t, 2)
        except Exception as exc:
            logger.warning("could not fetch video info: %s", exc)
            return {}, round(time.time() - t, 2)

    llm_task = asyncio.create_task(_run_llm())
    vi_task = asyncio.create_task(_run_vi())

    summary, timings["llm_summarize"] = await llm_task
    video_info_dict, timings["video_info"] = await vi_task

    # 5. Optional short summary
    short_summary: str | None = None
    if include_short_summary:
        t_short = time.time()
        try:
            short_summary = await summarize_short(
                summary,
                llm_provider=settings.llm_provider,
                lmstudio_url=settings.lmstudio_url,
                lmstudio_model=settings.lmstudio_model,
                ollama_url=settings.ollama_url,
                ollama_model=settings.ollama_model,
                llm_timeout=settings.llm_timeout,
                llm_max_tokens=settings.llm_max_tokens,
            )
        except Exception as exc:
            logger.warning("short summary failed: %s", exc)
        timings["llm_shorten"] = round(time.time() - t_short, 2)

    # 6. Build result
    video_info = VideoInfo(
        title=video_info_dict.get("title", ""),
        description=video_info_dict.get("description", ""),
        url=video_info_dict.get("url", url),
        thumbnail=video_info_dict.get("thumbnail", ""),
        links=video_info_dict.get("links", []),
    )

    timings["total"] = round(time.time() - t0, 2)

    logger.info("digest complete: %s timings=%s", url_hash, timings)

    return DigestResult(
        transcript=transcript,
        summary=summary,
        short_summary=short_summary,
        video_info=video_info,
        timings=timings,
        cached=cached,
    )
