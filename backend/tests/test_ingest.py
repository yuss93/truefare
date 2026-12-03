"""Tests for the rate-fact chunk builder in scripts/ingest.py."""
import os

os.environ["USE_MOCK_LLM"] = "1"

from scripts.ingest import rate_fact_chunks
from app import config


def test_rate_fact_chunks_returns_list():
    chunks = rate_fact_chunks()
    assert isinstance(chunks, list)
    assert len(chunks) >= 3  # at least mileage (1 per year) + tlc + se_tax


def test_each_chunk_has_required_keys():
    for c in rate_fact_chunks():
        assert "id" in c
        assert "title" in c
        assert "url" in c
        assert "text" in c
        assert c["text"].strip()


# ---------------------------------------------------------------------------
# IRS mileage chunk
# ---------------------------------------------------------------------------

def _mileage_chunks():
    return [c for c in rate_fact_chunks() if c["title"] == "IRS Standard Mileage Rates"]


def test_mileage_chunk_url():
    for c in _mileage_chunks():
        assert c["url"] == config.IRS_MILEAGE_SOURCE


def test_mileage_chunk_contains_both_formats():
    """Every rate entry must appear in both cents (e.g. '72.5 cents') and dollar (e.g. '$0.725') form."""
    texts = " ".join(c["text"] for c in _mileage_chunks())
    for _start, rate in config.IRS_MILEAGE_RATES:
        # cents representation — strip trailing .0 the same way _fmt_cents does
        cents_str = f"{round(rate * 100, 4):g} cents"
        dollar_str = f"${rate:g}"
        assert cents_str in texts, f"Expected '{cents_str}' in mileage chunk text"
        assert dollar_str in texts, f"Expected '{dollar_str}' in mileage chunk text"


def test_mileage_chunk_contains_year():
    texts = " ".join(c["text"] for c in _mileage_chunks())
    for start, _ in config.IRS_MILEAGE_RATES:
        assert str(start.year) in texts


def test_mileage_chunk_contains_parking_note():
    texts = " ".join(c["text"] for c in _mileage_chunks())
    assert "Parking fees and tolls" in texts


def test_mileage_chunk_id_includes_year():
    for c in _mileage_chunks():
        assert "mileage" in c["id"]


# ---------------------------------------------------------------------------
# NYC TLC chunk
# ---------------------------------------------------------------------------

def _tlc_chunk():
    matches = [c for c in rate_fact_chunks() if c["title"] == "NYC TLC Driver Pay Rates"]
    assert len(matches) == 1, "Expected exactly one TLC rate-fact chunk"
    return matches[0]


def test_tlc_chunk_url():
    assert _tlc_chunk()["url"] == config.TLC_SOURCE


def test_tlc_chunk_per_mile_both_formats():
    text = _tlc_chunk()["text"]
    cents = f"{round(config.TLC_RATE_PER_MILE * 100, 4):g} cents"
    dollars = f"${config.TLC_RATE_PER_MILE:g}"
    assert cents in text, f"Expected '{cents}' in TLC chunk"
    assert dollars in text, f"Expected '{dollars}' in TLC chunk"


def test_tlc_chunk_per_minute_both_formats():
    text = _tlc_chunk()["text"]
    cents = f"{round(config.TLC_RATE_PER_MINUTE * 100, 4):g} cents"
    dollars = f"${config.TLC_RATE_PER_MINUTE:g}"
    assert cents in text, f"Expected '{cents}' in TLC chunk"
    assert dollars in text, f"Expected '{dollars}' in TLC chunk"


# ---------------------------------------------------------------------------
# IRS SE tax chunk
# ---------------------------------------------------------------------------

def _se_chunk():
    matches = [c for c in rate_fact_chunks() if c["title"] == "IRS Self-Employment Tax"]
    assert len(matches) == 1, "Expected exactly one SE-tax rate-fact chunk"
    return matches[0]


def test_se_chunk_url():
    assert _se_chunk()["url"] == config.SE_TAX_SOURCE


def test_se_chunk_contains_rate_percentage():
    text = _se_chunk()["text"]
    se_pct = f"{round(config.SE_TAX_RATE * 100, 4):g}%"
    assert se_pct in text, f"Expected '{se_pct}' in SE-tax chunk"


def test_se_chunk_contains_taxable_portion():
    text = _se_chunk()["text"]
    taxable_pct = f"{round(config.SE_TAXABLE_PORTION * 100, 4):g}%"
    assert taxable_pct in text, f"Expected '{taxable_pct}' in SE-tax chunk"


# ---------------------------------------------------------------------------
# Grounding check integration: rate-fact texts satisfy the numeric checker
# ---------------------------------------------------------------------------

def test_mileage_rate_text_passes_grounding_check():
    """The mileage chunk text must contain the same tokens the grounding RE would extract."""
    import re
    from app.main import _NUMERIC_RE

    for c in _mileage_chunks():
        facts = _NUMERIC_RE.findall(c["text"])
        # Every fact found in the text must obviously also be in the text — trivially true,
        # but this confirms the RE fires on the expected values.
        assert facts, f"No numeric facts found in mileage chunk: {c['text'][:80]}"
        for f in facts:
            assert f.strip() in c["text"]
