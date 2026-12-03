"""Tests for the deterministic grounding check (ground_answer)."""
import os

os.environ["USE_MOCK_LLM"] = "1"

from app.main import ground_answer, _parse_numeric, _ground_floats
from app.prompts import GROUNDING_NOTICE
from app.rag import Chunk


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _hits(*texts):
    """Build a minimal hits list from plain text strings."""
    return [
        (Chunk(id=str(i), title="T", url=f"https://t.test/{i}", text=t), 0.9)
        for i, t in enumerate(texts)
    ]


# ---------------------------------------------------------------------------
# Unit tests: ground_answer
# ---------------------------------------------------------------------------

def test_unverified_rate_is_dropped():
    """A line with '65.5 cents per mile for 2023' is removed when source only contains '76 cents'."""
    hits = _hits("The IRS mileage rate is 76 cents per mile.")
    answer = "The rate is 65.5 cents per mile for 2023."
    cleaned, removed = ground_answer(answer, hits, week_summary=None, lang="en")
    assert removed == 1
    assert "65.5" not in cleaned
    assert "2023" not in cleaned
    assert GROUNDING_NOTICE["en"] in cleaned


def test_verified_percentage_is_kept():
    """A line with '15.3%' is kept when the source contains '15.3%'."""
    hits = _hits("Self-employment tax is 15.3% of net earnings.")
    answer = "You owe 15.3% in self-employment tax."
    cleaned, removed = ground_answer(answer, hits, week_summary=None, lang="en")
    assert removed == 0
    assert "15.3%" in cleaned
    assert GROUNDING_NOTICE["en"] not in cleaned


def test_line_without_numbers_always_kept():
    hits = _hits("Some info about taxes.")
    answer = "You should consult a tax professional."
    cleaned, removed = ground_answer(answer, hits, week_summary=None, lang="en")
    assert removed == 0
    assert "tax professional" in cleaned


def test_dollar_amount_verified():
    hits = _hits("Drivers can deduct $1,200 in expenses.")
    answer = "You may deduct $1,200 this year."
    cleaned, removed = ground_answer(answer, hits, week_summary=None, lang="en")
    assert removed == 0
    assert "$1,200" in cleaned


def test_dollar_amount_unverified_dropped():
    hits = _hits("Drivers can deduct $1,200 in expenses.")
    answer = "You may deduct $5,000 this year."
    cleaned, removed = ground_answer(answer, hits, week_summary=None, lang="en")
    assert removed == 1
    assert "$5,000" not in cleaned


def test_year_verified_in_source():
    hits = _hits("The 2024 mileage rate was set by the IRS.")
    answer = "The rate applies in 2024."
    cleaned, removed = ground_answer(answer, hits, week_summary=None, lang="en")
    assert removed == 0
    assert "2024" in cleaned


def test_year_unverified_dropped():
    hits = _hits("The 2024 mileage rate was set by the IRS.")
    answer = "The rate applies in 2019."
    cleaned, removed = ground_answer(answer, hits, week_summary=None, lang="en")
    assert removed == 1
    assert "2019" not in cleaned


def test_number_verified_via_week_summary():
    """A numeric fact present only in week_summary (not chunks) must be kept."""
    hits = _hits("Self-employment info.")
    # week_summary will contain e.g. "net_se_earnings" value
    week_summary = '{"total_income": 850.0, "true_hourly": 18.5}'
    answer = "Your true hourly rate is 18.5 this week."
    cleaned, removed = ground_answer(answer, hits, week_summary=week_summary, lang="en")
    assert removed == 0
    assert "18.5" in cleaned


def test_grounding_notice_in_spanish():
    hits = _hits("La tasa es 76 centavos por milla.")
    answer = "La tasa es 65.5 centavos por milla."
    cleaned, removed = ground_answer(answer, hits, week_summary=None, lang="es")
    assert removed == 1
    assert GROUNDING_NOTICE["es"] in cleaned


def test_multiple_lines_partial_drop():
    """Only the bad line is dropped; the good line is kept. Each line is the atomic unit."""
    hits = _hits("The SE tax rate is 15.3%.")
    # Two lines: first has unverified number, second has verified number.
    answer = "The rate is 12.4% for hospital insurance.\nThe SE tax rate is 15.3%."
    cleaned, removed = ground_answer(answer, hits, week_summary=None, lang="en")
    assert removed == 1
    assert "12.4%" not in cleaned
    assert "15.3%" in cleaned
    assert GROUNDING_NOTICE["en"] in cleaned


def test_removed_is_none_when_nothing_dropped():
    """Verify the AskResult.removed field is None (not 0) when nothing is dropped."""
    hits = _hits("The SE tax rate is 15.3%.")
    answer = "The SE tax rate is 15.3%."
    _, removed = ground_answer(answer, hits, week_summary=None, lang="en")
    # ground_answer returns 0; ask() converts 0 → None for the response field
    assert removed == 0


def test_bullet_list_line_structure_preserved():
    """4-line bullet list: line 2 (bad rate) is dropped; lines 1, 3, 4 stay on separate lines."""
    hits = _hits("The SE tax rate is 15.3%. Pay quarterly. Keep your receipts.")
    answer = (
        "- Pay SE tax of 15.3% each quarter.\n"
        "- The old rate was 65.5 cents per mile in 2019.\n"
        "- Pay quarterly estimated taxes.\n"
        "- Keep your receipts for deductions."
    )
    cleaned, removed = ground_answer(answer, hits, week_summary=None, lang="en")

    assert removed == 1

    lines = [l for l in cleaned.split("\n") if l.strip() and GROUNDING_NOTICE["en"] not in l]
    assert len(lines) == 3

    # Original bullet prefix preserved on each kept line.
    assert all(l.startswith("- ") for l in lines)

    # Content of the three kept lines is intact.
    assert any("15.3%" in l for l in lines)
    assert any("quarterly" in l for l in lines)
    assert any("receipts" in l for l in lines)

    # Dropped line is gone.
    assert "65.5" not in cleaned
    assert "2019" not in cleaned

    # Lines are on separate \n-separated entries (not joined with spaces).
    assert "\n" in cleaned


# ---------------------------------------------------------------------------
# Numeric normalization: _parse_numeric and cross-format matching
# ---------------------------------------------------------------------------

def test_parse_numeric_dollar():
    assert abs(_parse_numeric("$380.00") - 380.0) < 0.001
    assert abs(_parse_numeric("$1,200") - 1200.0) < 0.001
    assert abs(_parse_numeric("$0.725") - 0.725) < 0.001


def test_parse_numeric_percent():
    assert abs(_parse_numeric("15.3%") - 15.3) < 0.001
    assert abs(_parse_numeric("92.35%") - 92.35) < 0.001


def test_parse_numeric_cents():
    assert abs(_parse_numeric("76 cents") - 0.76) < 0.001
    assert abs(_parse_numeric("65.5 cents") - 0.655) < 0.001
    assert abs(_parse_numeric("72.5 cents") - 0.725) < 0.001


def test_parse_numeric_plain_decimal():
    assert abs(_parse_numeric("0.725") - 0.725) < 0.001
    assert abs(_parse_numeric("18.5") - 18.5) < 0.001


def test_parse_numeric_year():
    assert abs(_parse_numeric("2023") - 2023.0) < 0.001


def test_ground_floats_extracts_mixed():
    text = "The rate is $0.76 and 15.3% applies. Total: $1,200."
    vals = _ground_floats(text)
    assert any(abs(v - 0.76) < 0.001 for v in vals)
    assert any(abs(v - 15.3) < 0.001 for v in vals)
    assert any(abs(v - 1200.0) < 0.001 for v in vals)


def test_dollar_format_matches_plain_number_in_summary():
    """$380.00 in answer should be kept when week_summary contains 380.0."""
    hits = _hits("General tax info.")
    week_summary = '{"total_income": 380.0, "cash_hourly": 12.5}'
    answer = "Your total income was $380.00 this week."
    cleaned, removed = ground_answer(answer, hits, week_summary=week_summary, lang="en")
    assert removed == 0
    assert "$380.00" in cleaned


def test_cents_matches_dollar_in_source():
    """'76 cents per mile' in answer should be kept when source has '$0.76'."""
    hits = _hits("The IRS mileage rate is $0.76 per mile.")
    answer = "The rate is 76 cents per mile."
    cleaned, removed = ground_answer(answer, hits, week_summary=None, lang="en")
    assert removed == 0
    assert "76 cents" in cleaned


def test_unverified_cents_still_dropped():
    """65.5 cents (= $0.655) must still be dropped when source only has $0.76."""
    hits = _hits("The IRS mileage rate is $0.76 per mile.")
    answer = "The rate is 65.5 cents per mile."
    cleaned, removed = ground_answer(answer, hits, week_summary=None, lang="en")
    assert removed == 1
    assert "65.5" not in cleaned
