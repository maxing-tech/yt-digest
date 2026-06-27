from unittest.mock import MagicMock, patch

import pytest

from yt_digest._transcriber import (
    _resolve_device,
    load_model,
    transcribe_audio,
)


class TestResolveDevice:
    def test_returns_explicit_device(self):
        assert _resolve_device("cpu") == "cpu"
        assert _resolve_device("cuda") == "cuda"

    def test_auto_falls_back_to_cpu_when_no_cuda(self):
        import builtins
        real_import = builtins.__import__

        def mock_import(name, *args, **kwargs):
            if name == "ctranslate2":
                raise ImportError("no ctranslate2")
            return real_import(name, *args, **kwargs)

        with patch.object(builtins, "__import__", side_effect=mock_import):
            result = _resolve_device("auto")
            assert result == "cpu"

    def test_auto_detects_cuda(self):
        with patch("yt_digest._transcriber.ctranslate2", create=True) as mock_ct2:
            mock_ct2.get_cuda_device_count.return_value = 1
            result = _resolve_device("auto")
            assert result == "cuda"


class TestLoadModel:
    def test_loads_model_on_cpu(self):
        with patch("yt_digest._transcriber.WhisperModel") as mock_whisper:
            load_model(whisper_model="tiny", device="cpu", compute_type="int8")
            mock_whisper.assert_called_once_with(
                "tiny", device="cpu", compute_type="int8"
            )

    def test_falls_back_to_cpu_when_cuda_fails(self):
        with patch("yt_digest._transcriber.WhisperModel") as mock_whisper:
            mock_whisper.side_effect = [
                RuntimeError("CUDA error: libcublas not found"),
                MagicMock(),
            ]
            load_model(whisper_model="tiny", device="cuda", compute_type="auto")
            assert mock_whisper.call_count == 2
            assert mock_whisper.call_args_list[1][1]["device"] == "cpu"


class TestTranscribeAudio:
    @pytest.mark.asyncio
    async def test_raises_when_model_not_loaded(self, settings):
        with patch("yt_digest._transcriber._model", None):
            with pytest.raises(RuntimeError, match="whisper model not loaded"):
                await transcribe_audio(
                    "/fake/path.wav",
                    transcript_cache_dir=settings.transcript_cache_dir,
                    transcript_cache_ttl=settings.transcript_cache_ttl,
                )

    @pytest.mark.asyncio
    async def test_returns_cached_transcript(self, settings):
        mock_segments = MagicMock()
        mock_segments.text = "cached transcript"

        mock_model = MagicMock()
        mock_model.transcribe.return_value = ([mock_segments], MagicMock())

        with patch("yt_digest._transcriber._model", mock_model), \
             patch("yt_digest._transcriber._device", "cpu"), \
             patch("yt_digest._transcriber._cache", {}):
            result1 = await transcribe_audio(
                "/fake/cached_key.wav",
                transcript_cache_dir=settings.transcript_cache_dir,
                transcript_cache_ttl=settings.transcript_cache_ttl,
            )
            assert result1 == "cached transcript"

            mock_model.transcribe.reset_mock()
            result2 = await transcribe_audio(
                "/fake/cached_key.wav",
                transcript_cache_dir=settings.transcript_cache_dir,
                transcript_cache_ttl=settings.transcript_cache_ttl,
            )
            assert result2 == "cached transcript"
            mock_model.transcribe.assert_not_called()
