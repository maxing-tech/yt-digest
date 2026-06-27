import asyncio
import hashlib
import logging
from pathlib import Path

import ffmpeg
from yt_dlp import YoutubeDL

logger = logging.getLogger("yt_digest")


def _hash_url(url: str) -> str:
    return hashlib.sha256(url.encode()).hexdigest()[:16]


def _ytdl_opts(outtmpl: str, cookies_file: str | None = None, skip_ssl_verify: bool = False) -> dict:
    opts: dict = {
        "outtmpl": str(outtmpl),
        "format": "bestaudio/best",
        "quiet": True,
        "no_warnings": True,
        "nocheckcertificate": skip_ssl_verify,
        "useragent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    }
    if cookies_file:
        opts["cookiefile"] = cookies_file
    return opts


async def download_audio(
    url: str,
    *,
    audio_cache_dir: Path,
    cookies_file: str | None = None,
    skip_ssl_verify: bool = False,
) -> str:
    key = _hash_url(url)
    out_path = audio_cache_dir / f"{key}.wav"

    if out_path.exists():
        logger.info("audio cached: %s", out_path)
        return str(out_path)

    audio_cache_dir.mkdir(parents=True, exist_ok=True)

    ydl_opts = _ytdl_opts(
        outtmpl=str(audio_cache_dir / f"{key}.%(ext)s"),
        cookies_file=cookies_file,
        skip_ssl_verify=skip_ssl_verify,
    )

    def _extract():
        with YoutubeDL(ydl_opts) as ydl:
            ydl.extract_info(url, download=True)

    await asyncio.get_running_loop().run_in_executor(None, _extract)

    candidates = sorted(
        audio_cache_dir.glob(f"{key}.*"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    if not candidates:
        raise RuntimeError("no audio file downloaded")

    audio_path = candidates[0]

    if audio_path.suffix.lower() != ".wav":
        wav_path = audio_cache_dir / f"{key}.wav"
        try:
            ffmpeg.input(str(audio_path)).output(str(wav_path)).run(
                overwrite_output=True, quiet=True
            )
            audio_path.unlink()
            audio_path = wav_path
        except Exception as exc:
            logger.warning(
                "ffmpeg conversion failed, using original format (may not be supported by whisper): %s",
                exc,
            )

    logger.info("audio downloaded: %s", audio_path)
    return str(audio_path)
