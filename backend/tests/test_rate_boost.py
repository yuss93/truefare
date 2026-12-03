"""Tests for rate-fact injection (_inject_rate_chunks) and the /api/ask integration."""
import json
import os

os.environ["USE_MOCK_LLM"] = "1"

from app.main import _inject_rate_chunks, _RATE_BOOST_RE
from app.rag import Chunk


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _chunk(id_, title, url, text):
    return Chunk(id=id_, title=title, url=url, text=text)


def _hit(c, score=0.8):
    return (c, score)


MILEAGE_CHUNK = _chunk(
    "rate#mileage#2026",
    "IRS Standard Mileage Rates",
    "https://www.irs.gov/tax-professionals/standard-mileage-rates",
    "The IRS business standard mileage rate for 2026 is 72.5 cents per mile ($0.725).",
)

PHONE_CHUNK = _chunk(
    "web#phone",
    "Phone Deductions",
    "https://example.test/phone",
    "You can deduct the business portion of your phone bill.",
)

TLC_CHUNK = _chunk(
    "rate#tlc",
    "NYC TLC Driver Pay Rates",
    "https://www.nyc.gov/site/tlc/about/driver-pay-rates.page",
    "NYC TLC minimum pay is 128.3 cents per mile ($1.283 per mile).",
)


# ---------------------------------------------------------------------------
# Unit tests: _inject_rate_chunks
# ---------------------------------------------------------------------------

def test_no_injection_for_unrelated_query():
    """Non-financial queries must not trigger injection."""
    hits = [_hit(PHONE_CHUNK)]
    result = _inject_rate_chunks.__wrapped__(hits, "how do I contact support?") \
        if hasattr(_inject_rate_chunks, "__wrapped__") \
        else _inject_rate_chunks(hits, "how do I contact support?")
    # The function uses module-level _rate_chunks; patch it temporarily.
    import app.main as m
    original = m._rate_chunks
    m._rate_chunks = [MILEAGE_CHUNK, TLC_CHUNK]
    try:
        result = _inject_rate_chunks(hits, "how do I contact support?")
        assert result == hits  # unchanged
    finally:
        m._rate_chunks = original


def test_injection_for_deduction_query():
    """'deductions' query triggers injection; mileage chunk comes first."""
    import app.main as m
    original = m._rate_chunks
    m._rate_chunks = [MILEAGE_CHUNK, TLC_CHUNK]
    try:
        hits = [_hit(PHONE_CHUNK)]
        result = _inject_rate_chunks(hits, "what are my deductions")
        ids = [c.id for c, _ in result]
        assert ids[0] == "rate#mileage#2026"   # mileage first
        assert "web#phone" in ids              # original hit preserved
        assert len(result) == 3                # mileage + tlc + phone
    finally:
        m._rate_chunks = original


def test_no_duplicate_injection():
    """If the mileage chunk is already in hits, it must not be added again."""
    import app.main as m
    original = m._rate_chunks
    m._rate_chunks = [MILEAGE_CHUNK]
    try:
        hits = [_hit(MILEAGE_CHUNK, 0.9)]
        result = _inject_rate_chunks(hits, "mileage deduction")
        ids = [c.id for c, _ in result]
        assert ids.count("rate#mileage#2026") == 1
    finally:
        m._rate_chunks = original


def test_mileage_before_other_rate_chunks():
    """Non-mileage rate chunks come after the mileage chunk."""
    import app.main as m
    original = m._rate_chunks
    m._rate_chunks = [TLC_CHUNK, MILEAGE_CHUNK]  # TLC listed first in _rate_chunks
    try:
        result = _inject_rate_chunks([], "vehicle expenses")
        ids = [c.id for c, _ in result]
        assert ids.index("rate#mileage#2026") < ids.index("rate#tlc")
    finally:
        m._rate_chunks = original


def test_rate_boost_re_matches_expected_keywords():
    trigger = [
        "what are my deductions",
        "can I deduct my car",
        "mileage write off",
        "vehicle expenses",
        "tax deductible",
        "how do I handle taxes",
        "miles driven",
        "expense tracking",
    ]
    for q in trigger:
        assert _RATE_BOOST_RE.search(q), f"Expected match for: {q!r}"


def test_rate_boost_re_no_match_for_unrelated():
    no_trigger = [
        "how do I contact Uber support",
        "when is my next ride",
        "how to change my bank account",
    ]
    for q in no_trigger:
        assert not _RATE_BOOST_RE.search(q), f"Unexpected match for: {q!r}"


# ---------------------------------------------------------------------------
# Integration test: /api/ask with rate-boost injection
# ---------------------------------------------------------------------------

def test_api_deduction_query_includes_mileage_source(tmp_path, monkeypatch):
    """'what are my deductions' with a retriever that returns only a phone-bill chunk
    must include the mileage rate-fact chunk as a source in the response."""
    rows = [
        {"id": "web#phone", "title": "Phone Deductions",
         "url": "https://example.test/phone",
         "text": "You can deduct the business portion of your phone bill as an expense."},
        # Rate-fact chunk that should be injected:
        {"id": "rate#mileage#2026", "title": "IRS Standard Mileage Rates",
         "url": "https://www.irs.gov/tax-professionals/standard-mileage-rates",
         "text": "The IRS business standard mileage rate for 2026 is 72.5 cents per mile ($0.725)."},
    ]
    chunks_file = tmp_path / "chunks.jsonl"
    chunks_file.write_text("\n".join(json.dumps(r) for r in rows))
    monkeypatch.setenv("CHUNKS_PATH", str(chunks_file))

    import importlib
    import app.config, app.main
    importlib.reload(app.config)
    importlib.reload(app.main)
    from fastapi.testclient import TestClient

    client = TestClient(app.main.app)
    res = client.post("/api/ask", json={"question": "what are my deductions"}).json()

    source_urls = [s["url"] for s in res["sources"]]
    assert "https://www.irs.gov/tax-professionals/standard-mileage-rates" in source_urls, (
        f"Mileage source not found in sources: {source_urls}"
    )
