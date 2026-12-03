"""Tests for answer guardrails: URL stripping, invalid-citation removal, no-sources path."""
import json
import os

os.environ["USE_MOCK_LLM"] = "1"

from app.main import sanitize_answer
from app.prompts import NO_SOURCE_ANSWERS


# ---------------------------------------------------------------------------
# Unit tests: sanitize_answer
# ---------------------------------------------------------------------------

def test_strips_https_url():
    raw = "See https://irs.gov/est for details [1]."
    result = sanitize_answer(raw, num_sources=1)
    assert "https://" not in result
    assert "irs.gov" not in result
    assert "[1]" in result  # valid citation kept


def test_strips_http_url():
    raw = "Visit http://example.com/page and read [2]."
    result = sanitize_answer(raw, num_sources=2)
    assert "http://" not in result
    assert "example.com" not in result
    assert "[2]" in result


def test_removes_out_of_range_citation():
    # Only 2 sources — [3] and [0] must be dropped, [1] and [2] kept.
    raw = "Quarterly payments [1] are required [3] by the IRS [2] sometimes [0]."
    result = sanitize_answer(raw, num_sources=2)
    assert "[1]" in result
    assert "[2]" in result
    assert "[3]" not in result
    assert "[0]" not in result


def test_removes_citation_when_zero_sources():
    raw = "The rate is 67 cents [1]."
    result = sanitize_answer(raw, num_sources=0)
    assert "[1]" not in result


def test_collapses_double_spaces():
    # A URL removal can leave a double space; it must be collapsed.
    raw = "Go to https://irs.gov/x  for info."
    result = sanitize_answer(raw, num_sources=0)
    assert "  " not in result


def test_multiple_urls_in_one_answer():
    raw = "Check https://irs.gov/est or https://tlc.nyc/rates for more."
    result = sanitize_answer(raw, num_sources=0)
    assert "https://" not in result
    assert "for more" in result  # surrounding text preserved


# ---------------------------------------------------------------------------
# Integration tests: /api/ask with no matching sources
# ---------------------------------------------------------------------------

def _client_with_chunks(tmp_path, monkeypatch, rows):
    chunks_file = tmp_path / "chunks.jsonl"
    chunks_file.write_text("\n".join(json.dumps(r) for r in rows))
    monkeypatch.setenv("CHUNKS_PATH", str(chunks_file))

    import importlib
    import app.config, app.main
    importlib.reload(app.config)
    importlib.reload(app.main)
    from fastapi.testclient import TestClient
    return TestClient(app.main.app)


def test_no_sources_returns_fixed_answer_en(tmp_path, monkeypatch):
    # Empty knowledge base → no hits → fixed answer, no LLM call.
    client = _client_with_chunks(tmp_path, monkeypatch, [])
    res = client.post("/api/ask", json={"question": "what is the mileage rate?"}).json()
    assert res["sources"] == []
    assert res["model"] is None  # LLM was never called
    assert "IRS" in res["answer"]


def test_no_sources_returns_fixed_answer_es(tmp_path, monkeypatch):
    client = _client_with_chunks(tmp_path, monkeypatch, [])
    res = client.post("/api/ask", json={"question": "cuál es la tasa?", "lang": "es"}).json()
    assert res["sources"] == []
    assert res["answer"] == NO_SOURCE_ANSWERS["es"]


def test_no_sources_returns_fixed_answer_bn(tmp_path, monkeypatch):
    client = _client_with_chunks(tmp_path, monkeypatch, [])
    res = client.post("/api/ask", json={"question": "কী হার?", "lang": "bn"}).json()
    assert res["sources"] == []
    assert res["answer"] == NO_SOURCE_ANSWERS["bn"]


# ---------------------------------------------------------------------------
# Integration test: sanitizer applied to real (mock) LLM output
# ---------------------------------------------------------------------------

def test_api_strips_url_from_mock_answer(tmp_path, monkeypatch):
    """The mock LLM echoes the user message which contains source URLs; they must be stripped."""
    rows = [
        {"id": "x1", "title": "IRS Mileage", "url": "https://irs.gov/mileage",
         "text": "The standard mileage rate for business driving is set annually by the IRS."},
    ]
    client = _client_with_chunks(tmp_path, monkeypatch, rows)
    res = client.post("/api/ask", json={"question": "standard mileage rate business"}).json()
    # The mock echoes the user message which embeds the URL — sanitizer must remove it.
    assert "https://" not in res["answer"]
    assert len(res["sources"]) == 1
