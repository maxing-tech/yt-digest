class YtDigestError(Exception):
    """Base class for all yt-digest errors. Catch this for any library error."""


class InvalidURLError(YtDigestError):
    """URL is not a YouTube URL or is malformed."""


class DownloadError(YtDigestError):
    """yt-dlp failed or returned no audio file."""


class TranscriptionError(YtDigestError):
    """faster-whisper failed, returned empty, or the model could not be loaded."""


class LLMError(YtDigestError):
    """LLM provider is unreachable, returned an error, or returned an empty response."""


class ConfigurationError(YtDigestError):
    """Settings are invalid (e.g., unknown model name, unreachable URL on construction)."""
