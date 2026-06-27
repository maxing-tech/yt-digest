import logging
import time

import aiohttp

logger = logging.getLogger("yt_digest")

SUMMARIZE_SYSTEM = (
    "You are a video summarization engine. "
    "Create a thorough, well-structured summary of the video transcript below.\n\n"
    "Format your response using markdown:\n\n"
    "## Overview\n"
    "A 2-3 sentence overview of what the video is about.\n\n"
    "## Key Points\n"
    "- Bullet points covering the main arguments, topics, or events\n"
    "- Include supporting details where relevant\n"
    "- Organize by topic if the video covers multiple subjects\n\n"
    "## Details & Context\n"
    "Additional context, notable quotes, or interesting details "
    "from the transcript that provide depth.\n\n"
    "Rules:\n"
    "- Only use information present in the transcript\n"
    "- Be thorough but avoid fluff — every sentence should add value\n"
    "- Use proper markdown formatting (headings, bullet points, bold for emphasis)"
)

SHORTEN_SYSTEM = (
    "Condense the following summary into 2-3 short sentences. "
    "Keep only the most essential information. "
    "Do not add any new information or commentary."
)

MAX_TRANSCRIPT_CHARS = 15_000

_provider_cache: tuple[str, float] = ("", 0.0)
_client_session: aiohttp.ClientSession | None = None


async def _get_session() -> aiohttp.ClientSession:
    global _client_session
    if _client_session is None or _client_session.closed:
        _client_session = aiohttp.ClientSession()
    return _client_session


async def check_provider(
    llm_provider: str,
    lmstudio_url: str,
    ollama_url: str,
) -> str:
    global _provider_cache
    if _provider_cache[0] and (time.time() - _provider_cache[1]) < 300:
        return _provider_cache[0]

    if llm_provider == "lmstudio":
        _provider_cache = ("lmstudio", time.time())
        return "lmstudio"
    if llm_provider == "ollama":
        _provider_cache = ("ollama", time.time())
        return "ollama"

    session = await _get_session()
    try:
        async with session.get(
            f"{lmstudio_url}/v1/models",
            timeout=aiohttp.ClientTimeout(total=3),
        ) as resp:
            if resp.status == 200:
                data = await resp.json()
                if isinstance(data, dict) and "data" in data:
                    logger.info("auto-detected lmstudio")
                    _provider_cache = ("lmstudio", time.time())
                    return "lmstudio"
    except Exception:
        pass

    try:
        async with session.get(
            f"{ollama_url}/api/tags",
            timeout=aiohttp.ClientTimeout(total=3),
        ) as resp:
            if resp.status == 200:
                data = await resp.json()
                if isinstance(data, dict) and "models" in data:
                    logger.info("auto-detected ollama")
                    _provider_cache = ("ollama", time.time())
                    return "ollama"
    except Exception:
        pass

    logger.warning("no LLM provider detected, falling back to lmstudio")
    _provider_cache = ("lmstudio", time.time())
    return "lmstudio"


async def _call_api(
    messages: list[dict],
    *,
    llm_provider: str,
    lmstudio_url: str,
    lmstudio_model: str,
    ollama_url: str,
    ollama_model: str,
    llm_timeout: int,
    llm_max_tokens: int,
) -> str:
    provider = await check_provider(
        llm_provider=llm_provider,
        lmstudio_url=lmstudio_url,
        ollama_url=ollama_url,
    )

    if provider == "ollama":
        url = f"{ollama_url}/api/chat"
        model = ollama_model
    else:
        url = f"{lmstudio_url}/v1/chat/completions"
        model = lmstudio_model

    payload = {
        "model": model,
        "messages": messages,
        "stream": False,
        "max_tokens": llm_max_tokens,
    }

    session = await _get_session()
    async with session.post(
        url,
        json=payload,
        timeout=aiohttp.ClientTimeout(total=llm_timeout),
    ) as resp:
        resp.raise_for_status()
        data = await resp.json()

        if "choices" in data and isinstance(data["choices"], list):
            return data["choices"][0]["message"]["content"]
        if "message" in data and isinstance(data["message"], dict):
            return data["message"]["content"]
        logger.warning("LLM returned unexpected response format: %s", list(data.keys())[:5])
        return ""


async def summarize(
    transcript: str,
    *,
    llm_provider: str,
    lmstudio_url: str,
    lmstudio_model: str,
    ollama_url: str,
    ollama_model: str,
    llm_timeout: int,
    llm_max_tokens: int,
) -> str:
    if len(transcript) > MAX_TRANSCRIPT_CHARS:
        transcript = transcript[:MAX_TRANSCRIPT_CHARS]
        logger.info("transcript truncated to %d chars", MAX_TRANSCRIPT_CHARS)
    messages = [
        {"role": "system", "content": SUMMARIZE_SYSTEM},
        {"role": "user", "content": f"TRANSCRIPT:\n{transcript}"},
    ]
    return await _call_api(
        messages,
        llm_provider=llm_provider,
        lmstudio_url=lmstudio_url,
        lmstudio_model=lmstudio_model,
        ollama_url=ollama_url,
        ollama_model=ollama_model,
        llm_timeout=llm_timeout,
        llm_max_tokens=llm_max_tokens,
    )


async def summarize_short(
    summary: str,
    *,
    llm_provider: str,
    lmstudio_url: str,
    lmstudio_model: str,
    ollama_url: str,
    ollama_model: str,
    llm_timeout: int,
    llm_max_tokens: int,
) -> str:
    messages = [
        {"role": "system", "content": SHORTEN_SYSTEM},
        {"role": "user", "content": summary},
    ]
    return await _call_api(
        messages,
        llm_provider=llm_provider,
        lmstudio_url=lmstudio_url,
        lmstudio_model=lmstudio_model,
        ollama_url=ollama_url,
        ollama_model=ollama_model,
        llm_timeout=llm_timeout,
        llm_max_tokens=llm_max_tokens,
    )
