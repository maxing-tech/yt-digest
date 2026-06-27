import asyncio
import logging
import time
from pathlib import Path

from faster_whisper import WhisperModel

logger = logging.getLogger("yt_digest")

_model: WhisperModel | None = None
_device: str = "cpu"
_whisper_model_name: str = "tiny"
_cache: dict[str, tuple[float, str]] = {}  # url_hash -> (timestamp, text)
_MAX_CACHE_SIZE = 128


def _resolve_device(device_pref: str) -> str:
    if device_pref != "auto":
        return device_pref
    try:
        import ctranslate2
        if ctranslate2.get_cuda_device_count() > 0:
            return "cuda"
    except Exception:
        pass
    return "cpu"


def load_model(
    whisper_model: str,
    device: str | None = None,
    compute_type: str | None = None,
):
    global _model, _device, _whisper_model_name
    if compute_type is None or compute_type == "auto":
        compute_type = "int8"
    _whisper_model_name = whisper_model
    _device = _resolve_device(device) if device else _resolve_device("auto")
    logger.info(
        "loading faster-whisper model: %s (device=%s, compute=%s)",
        whisper_model, _device, compute_type,
    )
    try:
        _model = WhisperModel(whisper_model, device=_device, compute_type=compute_type)
    except RuntimeError as exc:
        if _device == "cuda" and any(
            x in str(exc) for x in ("CUDA", "libcublas", "not found", "cannot be loaded")
        ):
            logger.warning("CUDA unavailable, falling back to CPU: %s", exc)
            _device = "cpu"
            compute_type = "int8"
            _model = WhisperModel(whisper_model, device=_device, compute_type=compute_type)
        else:
            raise
    logger.info("whisper model loaded (device=%s)", _device)


async def transcribe_audio(
    audio_path: str,
    *,
    transcript_cache_dir: Path,
    transcript_cache_ttl: int,
) -> str:
    global _model, _device, _cache
    if _model is None:
        raise RuntimeError("whisper model not loaded")

    key = Path(audio_path).stem
    now = time.time()

    cached = _cache.get(key)
    if cached and (now - cached[0]) < transcript_cache_ttl:
        logger.info("transcript cache hit: %s", key)
        _cache[key] = (now, cached[1])
        return cached[1]

    transcript_cache_dir.mkdir(parents=True, exist_ok=True)

    def _transcribe():
        segments, info = _model.transcribe(audio_path, beam_size=5)
        text = " ".join(seg.text for seg in segments)
        return text

    try:
        text = await asyncio.get_running_loop().run_in_executor(None, _transcribe)
    except RuntimeError as exc:
        if _device == "cuda" and any(
            x in str(exc) for x in ("CUDA", "libcublas", "not found", "cannot be loaded")
        ):
            logger.warning("CUDA runtime error, reloading on CPU: %s", exc)
            load_model(whisper_model=_whisper_model_name, device="cpu")
            text = await asyncio.get_running_loop().run_in_executor(None, _transcribe)
        else:
            raise

    _cache[key] = (now, text)
    if len(_cache) > _MAX_CACHE_SIZE:
        oldest = min(_cache.items(), key=lambda x: x[1][0])
        del _cache[oldest[0]]
        logger.debug("evicted oldest transcript cache entry: %s", oldest[0])

    transcript_file = transcript_cache_dir / f"{key}.txt"
    transcript_file.write_text(text)

    logger.info("transcription complete: %d chars", len(text))
    return text
