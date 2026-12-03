"""Tests that duplicate-URL chunks are grouped into a single source."""
import json
import os

os.environ["USE_MOCK_LLM"] = "1"

from app.rag import Chunk
from app.prompts import build_user_message


# ---------------------------------------------------------------------------
# Unit test: build_user_message groups by URL
# ---------------------------------------------------------------------------

def _make_hits(rows):
    """rows = list of (id, title, url, text); score is irrelevant for grouping."""
    return [(Chunk(id=r[0], title=r[1], url=r[2], text=r[3]), 0.9 - i * 0.1)
            for i, r in enumerate(rows)]


def test_prompt_groups_duplicate_urls():
    hits = _make_hits([
        ("a1", "IRS Estimated Taxes", "https://irs.gov/est", "Pay quarterly."),
        ("a2", "IRS Estimated Taxes", "https://irs.gov/est", "Use Form 1040-ES."),
        ("a3", "IRS Estimated Taxes", "https://irs.gov/est", "Underpayment penalty applies."),
        ("b1", "NYC TLC Rates",       "https://tlc.nyc/rates", "Minimum per-mile rate."),
    ])
    msg = build_user_message("How do I pay taxes?", hits, week_summary=None)

    # Exactly one [1] and one [2] — no [3] or [4]
    assert "[1]" in msg
    assert "[2]" in msg
    assert "[3]" not in msg
    assert "[4]" not in msg

    # [1] is the IRS URL, [2] is the TLC URL (order of first appearance)
    idx1 = msg.index("[1]")
    idx2 = msg.index("[2]")
    assert idx1 < idx2
    assert "https://irs.gov/est" in msg[idx1:idx2]
    assert "https://tlc.nyc/rates" in msg[idx2:]

    # All three passages from the IRS URL are merged under [1]
    assert "Pay quarterly." in msg
    assert "Use Form 1040-ES." in msg
    assert "Underpayment penalty applies." in msg


# ---------------------------------------------------------------------------
# Integration test: /api/ask returns exactly 2 deduplicated sources
# ---------------------------------------------------------------------------

def test_api_deduplicates_sources(tmp_path, monkeypatch):
    # Use rich, overlapping text so TF-IDF scores both URLs above the min_score threshold.
    rows = [
        {"id": "a1", "title": "IRS Estimated Taxes", "url": "https://irs.gov/est",
         "text": "Self-employed drivers pay estimated taxes quarterly to the IRS."},
        {"id": "a2", "title": "IRS Estimated Taxes", "url": "https://irs.gov/est",
         "text": "Use Form 1040-ES to calculate and pay quarterly estimated taxes."},
        {"id": "a3", "title": "IRS Estimated Taxes", "url": "https://irs.gov/est",
         "text": "An underpayment penalty applies if estimated taxes are not paid quarterly."},
        {"id": "b1", "title": "NYC TLC Driver Pay",   "url": "https://tlc.nyc/rates",
         "text": "NYC TLC sets minimum pay rates for rideshare drivers who pay taxes quarterly."},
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
    res = client.post("/api/ask", json={"question": "estimated taxes quarterly"}).json()

    assert len(res["sources"]) == 2
    urls = [s["url"] for s in res["sources"]]
    assert urls[0] == "https://irs.gov/est"
    assert urls[1] == "https://tlc.nyc/rates"
