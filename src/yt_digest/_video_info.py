import asyncio
import logging
import re

from yt_dlp import YoutubeDL

logger = logging.getLogger("yt_digest")

_URL_RE = re.compile(r"^https?://")


def _ytdl_opts(cookies_file: str | None = None, skip_ssl_verify: bool = False) -> dict:
    opts: dict = {
        "skip_download": True,
        "quiet": True,
        "no_warnings": True,
        "nocheckcertificate": skip_ssl_verify,
        "useragent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    }
    if cookies_file:
        opts["cookiefile"] = cookies_file
    return opts


def _extract_links(description: str) -> list[str]:
    links: list[str] = []
    for line in description.split("\n"):
        line = line.strip()
        if _URL_RE.match(line):
            links.append(line)
    return links


async def get_video_info(
    url: str,
    *,
    cookies_file: str | None = None,
    skip_ssl_verify: bool = False,
) -> dict:
    ydl_opts = _ytdl_opts(cookies_file=cookies_file, skip_ssl_verify=skip_ssl_verify)

    def _extract():
        with YoutubeDL(ydl_opts) as ydl:
            return ydl.extract_info(url, download=False)

    info = await asyncio.get_running_loop().run_in_executor(None, _extract)

    description = info.get("description", "") or ""
    title = info.get("title", "") or ""
    page_url = info.get("webpage_url", url) or url
    thumbnail = info.get("thumbnail", "") or ""

    links = _extract_links(description)

    return {
        "title": title,
        "description": description,
        "links": links,
        "url": page_url,
        "thumbnail": thumbnail,
    }
