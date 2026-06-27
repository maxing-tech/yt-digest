from dataclasses import dataclass


@dataclass(frozen=True)
class VideoInfo:
    """Metadata extracted from the YouTube page."""

    title: str
    """Video title."""

    description: str
    """Video description. May be empty string."""

    url: str
    """Canonical YouTube URL."""

    thumbnail: str
    """Thumbnail URL (usually https://i.ytimg.com/...). May be empty string."""

    links: list[str]
    """URLs extracted from the description (one per line, line-level match)."""


@dataclass(frozen=True)
class DigestResult:
    """The result of a digest() call."""

    transcript: str
    """Full transcript text from Whisper."""

    summary: str
    """Markdown-formatted summary. Sections: ## Overview, ## Key Points, ## Details & Context."""

    short_summary: str | None
    """2-3 sentence condensation. None if include_short_summary=False."""

    video_info: VideoInfo
    """Metadata extracted from the YouTube page."""

    timings: dict[str, float]
    """Per-stage timings in seconds. Keys: download, transcribe, llm_summarize, video_info, total."""

    cached: bool
    """True if any cache layer (audio, transcript, in-memory) short-circuited work."""
