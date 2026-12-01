import pytest

from app import config, llm


class Busy(Exception):
    def __str__(self):
        return "429 consumption_limit_reached"


def make(monkeypatch, behaviour):
    """behaviour: dict model_id -> list of results (Exception instance or str), consumed in order."""
    monkeypatch.setattr(config, "WATSONX_API_KEY", "x")
    monkeypatch.setattr(config, "WATSONX_PROJECT_ID", "y")
    monkeypatch.setattr(config, "GRANITE_MODEL_ID", "granite")
    monkeypatch.setattr(config, "FALLBACK_MODEL_ID", "fallback")
    monkeypatch.setattr(config, "MAX_RETRIES", 3)
    monkeypatch.setattr(config, "RETRY_BASE_DELAY", 0)
    g = llm.GraniteLLM()
    calls = []

    def fake(model_id, messages):
        calls.append(model_id)
        r = behaviour[model_id].pop(0)
        if isinstance(r, Exception):
            raise r
        return r

    g._chat_once = fake
    return g, calls


MSG = [{"role": "user", "content": "hi"}]


def test_retries_then_succeeds_on_granite(monkeypatch):
    g, calls = make(monkeypatch, {"granite": [Busy(), Busy(), "ok"]})
    assert g.chat(MSG) == "ok"
    assert calls == ["granite"] * 3 and g.last_model == "granite"


def test_falls_back_after_retries(monkeypatch):
    g, calls = make(monkeypatch, {"granite": [Busy()] * 3, "fallback": ["fb"]})
    assert g.chat(MSG) == "fb"
    assert calls == ["granite"] * 3 + ["fallback"] and g.last_model == "fallback"


def test_friendly_error_when_everything_busy(monkeypatch):
    g, _ = make(monkeypatch, {"granite": [Busy()] * 3, "fallback": [Busy()]})
    with pytest.raises(RuntimeError, match="busy"):
        g.chat(MSG)


def test_other_errors_are_not_retried(monkeypatch):
    g, calls = make(monkeypatch, {"granite": [ValueError("bad request")]})
    with pytest.raises(ValueError):
        g.chat(MSG)
    assert calls == ["granite"]
