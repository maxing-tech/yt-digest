from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from yt_digest._downloader import _hash_url, download_audio


class TestHashUrl:
    def test_returns_16_char_hex(self):
        result = _hash_url("https://youtube.com/watch?v=test")
        assert len(result) == 16
        assert all(c in "0123456789abcdef" for c in result)

    def test_different_urls_produce_different_hashes(self):
        h1 = _hash_url("https://youtube.com/watch?v=a")
        h2 = _hash_url("https://youtube.com/watch?v=b")
        assert h1 != h2

    def test_same_url_produces_same_hash(self):
        h1 = _hash_url("https://youtube.com/watch?v=test")
        h2 = _hash_url("https://youtube.com/watch?v=test")
        assert h1 == h2


class TestDownloadAudio:
    @pytest.mark.asyncio
    async def test_returns_cached_path_when_exists(self, settings, sample_url):
        key = _hash_url(sample_url)
        cached_file = settings.audio_cache_dir / f"{key}.wav"
        cached_file.write_text("fake audio")

        result = await download_audio(
            sample_url,
            audio_cache_dir=settings.audio_cache_dir,
        )

        assert result == str(cached_file)

    @pytest.mark.asyncio
    async def test_creates_cache_dir_if_missing(self, settings, sample_url):
        import shutil
        shutil.rmtree(settings.audio_cache_dir)

        with patch("yt_digest._downloader.YoutubeDL") as mock_ydl, \
             patch("yt_digest._downloader.ffmpeg"):
            mock_instance = MagicMock()
            mock_ydl.return_value.__enter__.return_value = mock_instance

            key = _hash_url(sample_url)
            audio_file = settings.audio_cache_dir / f"{key}.wav"
            audio_file.parent.mkdir(parents=True, exist_ok=True)
            audio_file.write_text("fake audio")

            result = await download_audio(
                sample_url,
                audio_cache_dir=settings.audio_cache_dir,
            )
            assert result == str(audio_file)

    @pytest.mark.asyncio
    async def test_raises_when_no_audio_downloaded(self, settings, sample_url):
        with patch("yt_digest._downloader.YoutubeDL") as mock_ydl:
            mock_instance = MagicMock()
            mock_ydl.return_value.__enter__.return_value = mock_instance

            with pytest.raises(RuntimeError, match="no audio file downloaded"):
                await download_audio(
                    sample_url,
                    audio_cache_dir=settings.audio_cache_dir,
                )
