"""No network or historical output writes in the regression suite."""
import pytest


@pytest.fixture(autouse=True)
def offline_only(monkeypatch, tmp_path):
    from src.optimizer.llm_client import DeepSeekClient

    def forbidden(*args, **kwargs):
        pytest.fail("Live model call attempted in offline regression")

    monkeypatch.setattr(DeepSeekClient, "chat", forbidden)
    monkeypatch.setenv("DEEPSEEK_API_KEY", "")
    monkeypatch.setattr("src.workflow.graph.ResultCache",
                        lambda *a, **kw: _isolated_cache(tmp_path))


def _isolated_cache(tmp_path):
    from src.utils.cache import ResultCache
    return ResultCache(tmp_path / "cache", enabled=False)
