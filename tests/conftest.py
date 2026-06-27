import tempfile
from pathlib import Path

import pytest

from yt_digest import Settings


@pytest.fixture
def tmp_cache_dirs():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        audio_dir = base / "audio"
        transcript_dir = base / "transcripts"
        audio_dir.mkdir()
        transcript_dir.mkdir()
        yield audio_dir, transcript_dir


@pytest.fixture
def settings(tmp_cache_dirs):
    audio_dir, transcript_dir = tmp_cache_dirs
    return Settings(
        audio_cache_dir=audio_dir,
        transcript_cache_dir=transcript_dir,
        transcript_cache_ttl=3600,
    )


@pytest.fixture
def sample_url():
    return "https://www.youtube.com/watch?v=dQw4w9WgXcQ"


@pytest.fixture(autouse=True)
def _reset_llm_globals():
    import yt_digest._llm as llm_mod
    llm_mod._client_session = None
    llm_mod._provider_cache = ("", 0.0)
    yield
    llm_mod._client_session = None
    llm_mod._provider_cache = ("", 0.0)
