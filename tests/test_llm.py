from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from yt_digest._llm import (
    MAX_TRANSCRIPT_CHARS,
    SUMMARIZE_SYSTEM,
    check_provider,
    summarize,
    summarize_short,
)


@pytest.fixture(autouse=True)
def _reset_provider_cache():
    import yt_digest._llm as llm_mod
    old_cache = llm_mod._provider_cache
    llm_mod._provider_cache = ("", 0.0)
    yield
    llm_mod._provider_cache = old_cache


@pytest.fixture
def llm_params():
    return dict(
        llm_provider="auto",
        lmstudio_url="http://127.0.0.1:1234",
        lmstudio_model="qwen3.5-2b",
        ollama_url="http://localhost:11434",
        ollama_model="llama3.2",
        llm_timeout=120,
        llm_max_tokens=800,
    )


def _make_mock_response(data: dict, status: int = 200):
    mock_resp = MagicMock()
    mock_resp.status = status
    mock_resp.__aenter__ = AsyncMock(return_value=mock_resp)
    mock_resp.__aexit__ = AsyncMock(return_value=None)
    mock_resp.json = AsyncMock(return_value=data)
    mock_resp.raise_for_status = MagicMock()
    return mock_resp


class TestCheckProvider:
    @pytest.mark.asyncio
    async def test_returns_lmstudio_when_explicit(self, llm_params):
        provider = await check_provider(
            llm_provider="lmstudio",
            lmstudio_url="http://127.0.0.1:1234",
            ollama_url="http://localhost:11434",
        )
        assert provider == "lmstudio"

    @pytest.mark.asyncio
    async def test_returns_ollama_when_explicit(self, llm_params):
        provider = await check_provider(
            llm_provider="ollama",
            lmstudio_url="http://127.0.0.1:1234",
            ollama_url="http://localhost:11434",
        )
        assert provider == "ollama"

    @pytest.mark.asyncio
    async def test_auto_detects_lmstudio_first(self, llm_params):
        mock_session = MagicMock()
        mock_session.closed = False

        mock_lm_resp = _make_mock_response({"data": [{"id": "model1"}]})
        mock_session.get = MagicMock(return_value=mock_lm_resp)

        with patch("yt_digest._llm._get_session", return_value=mock_session):
            provider = await check_provider(
                llm_provider="auto",
                lmstudio_url="http://127.0.0.1:1234",
                ollama_url="http://localhost:11434",
            )
            assert provider == "lmstudio"

    @pytest.mark.asyncio
    async def test_falls_back_to_ollama_when_lmstudio_fails(self, llm_params):
        mock_session = MagicMock()
        mock_session.closed = False

        mock_lm_resp = _make_mock_response({}, status=500)
        mock_oll_resp = _make_mock_response({"models": [{"name": "llama3"}]})

        mock_session.get = MagicMock(side_effect=[mock_lm_resp, mock_oll_resp])

        with patch("yt_digest._llm._get_session", return_value=mock_session):
            provider = await check_provider(
                llm_provider="auto",
                lmstudio_url="http://127.0.0.1:1234",
                ollama_url="http://localhost:11434",
            )
            assert provider == "ollama"


class TestSummarize:
    @pytest.mark.asyncio
    async def test_truncates_long_transcript(self, llm_params):
        long_text = "word " * (MAX_TRANSCRIPT_CHARS + 100)

        mock_resp = _make_mock_response({
            "choices": [{"message": {"content": "summary text"}}]
        })

        mock_session = MagicMock()
        mock_session.closed = False
        mock_session.post = MagicMock(return_value=mock_resp)

        with patch("yt_digest._llm._get_session", return_value=mock_session), \
             patch("yt_digest._llm.check_provider", return_value="lmstudio"):
            result = await summarize(long_text, **llm_params)
            assert result == "summary text"

    @pytest.mark.asyncio
    async def test_parses_choices_response_format(self, llm_params):
        mock_resp = _make_mock_response({
            "choices": [{"message": {"content": "markdown summary"}}]
        })

        mock_session = MagicMock()
        mock_session.closed = False
        mock_session.post = MagicMock(return_value=mock_resp)

        with patch("yt_digest._llm._get_session", return_value=mock_session), \
             patch("yt_digest._llm.check_provider", return_value="lmstudio"):
            result = await summarize("test transcript", **llm_params)
            assert result == "markdown summary"

    @pytest.mark.asyncio
    async def test_parses_message_response_format_ollama(self, llm_params):
        mock_resp = _make_mock_response({
            "message": {"content": "ollama summary"}
        })

        mock_session = MagicMock()
        mock_session.closed = False
        mock_session.post = MagicMock(return_value=mock_resp)

        with patch("yt_digest._llm._get_session", return_value=mock_session), \
             patch("yt_digest._llm.check_provider", return_value="ollama"):
            result = await summarize("test transcript", **llm_params)
            assert result == "ollama summary"

    @pytest.mark.asyncio
    async def test_uses_correct_prompt_structure(self, llm_params):
        mock_resp = _make_mock_response({
            "choices": [{"message": {"content": "ok"}}]
        })

        mock_session = MagicMock()
        mock_session.closed = False
        mock_session.post = MagicMock(return_value=mock_resp)

        with patch("yt_digest._llm._get_session", return_value=mock_session), \
             patch("yt_digest._llm.check_provider", return_value="lmstudio"):
            await summarize("hello world", **llm_params)

        call_args = mock_session.post.call_args
        payload = call_args[1]["json"]
        assert payload["messages"][0]["role"] == "system"
        assert payload["messages"][0]["content"] == SUMMARIZE_SYSTEM
        assert payload["messages"][1]["role"] == "user"
        assert "TRANSCRIPT:\nhello world" in payload["messages"][1]["content"]


class TestSummarizeShort:
    @pytest.mark.asyncio
    async def test_short_summary_call(self, llm_params):
        mock_resp = _make_mock_response({
            "choices": [{"message": {"content": "Short version."}}]
        })

        mock_session = MagicMock()
        mock_session.closed = False
        mock_session.post = MagicMock(return_value=mock_resp)

        with patch("yt_digest._llm._get_session", return_value=mock_session), \
             patch("yt_digest._llm.check_provider", return_value="lmstudio"):
            result = await summarize_short("A long summary text here", **llm_params)
            assert result == "Short version."
