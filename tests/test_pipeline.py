"""
Integration test for the full digest() pipeline.

Requires real infrastructure:
- LMStudio or Ollama running locally
- ffmpeg available on PATH
- Internet access for yt-dlp

Skip these tests in CI with: pytest -m "not integration"
"""

import pytest

from yt_digest import digest, YtDigestError, InvalidURLError


pytestmark = pytest.mark.integration


class TestDigestErrors:
    @pytest.mark.asyncio
    async def test_invalid_url_raises(self):
        with pytest.raises(InvalidURLError):
            await digest("not-a-url")

    @pytest.mark.asyncio
    async def test_non_youtube_url_raises(self):
        with pytest.raises(InvalidURLError):
            await digest("https://google.com")

    @pytest.mark.asyncio
    async def test_catches_by_base_class(self):
        try:
            await digest("not-a-url")
        except YtDigestError:
            pass
        else:
            pytest.fail("Expected YtDigestError")


class TestDigestIntegration:
    @pytest.mark.asyncio
    async def test_digest_real_youtube_url(self):
        """End-to-end test with a real short YouTube video.

        Requires LMStudio or Ollama running locally. Uses the 'tiny' whisper model.
        """
        url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"

        result = await digest(
            url,
            whisper_model="tiny",
            include_short_summary=True,
        )

        assert result.transcript
        assert len(result.transcript) > 10
        assert result.summary
        assert len(result.summary) > 20
        assert result.video_info.title
        assert result.video_info.url
        assert "total" in result.timings
        assert result.timings["total"] > 0

        if result.short_summary is not None:
            assert len(result.short_summary) > 10

    @pytest.mark.asyncio
    async def test_digest_returns_result_dataclass(self):
        url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
        result = await digest(url, whisper_model="tiny")

        from yt_digest import DigestResult, VideoInfo
        assert isinstance(result, DigestResult)
        assert isinstance(result.video_info, VideoInfo)
        assert isinstance(result.timings, dict)
        assert isinstance(result.cached, bool)

    @pytest.mark.asyncio
    async def test_digest_with_explicit_settings(self):
        from yt_digest import Settings

        url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
        config = Settings(
            whisper_model="tiny",
            llm_max_tokens=400,
        )
        result = await digest(url, config=config)
        assert result.summary
