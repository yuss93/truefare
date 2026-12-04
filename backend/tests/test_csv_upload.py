"""Tests for POST /api/week/csv.

Verifies that summed CSV totals match the equivalent /api/week call,
that tips are counted once (not doubled), that validation rejects
bad input with 422, and that python-multipart is not called against
a live watsonx endpoint (USE_MOCK_LLM is set before any import).
"""
import io
import json
import os

import pytest

os.environ["USE_MOCK_LLM"] = "1"


# ---------------------------------------------------------------------------
# Shared client fixture (re-uses test_api pattern of patching CHUNKS_PATH)
# ---------------------------------------------------------------------------

@pytest.fixture()
def client(tmp_path, monkeypatch):
    chunks = tmp_path / "chunks.jsonl"
    chunks.write_text(
        json.dumps({"id": "a", "title": "Mileage", "url": "https://example.test/m",
                    "text": "standard mileage rate"})
    )
    monkeypatch.setenv("CHUNKS_PATH", str(chunks))

    import importlib
    import app.config
    import app.main as app_main
    importlib.reload(app.config)
    importlib.reload(app_main)

    from fastapi.testclient import TestClient
    return TestClient(app_main.app)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_csv(*rows, header="date,earnings,tips,miles,minutes"):
    """Return bytes for a CSV with the given header and row tuples."""
    lines = [header] + [",".join(str(v) for v in r) for r in rows]
    return "\n".join(lines).encode()


def csv_upload(client, csv_bytes, hours_online=40.0, gas_cost=0.0, other_expenses=0.0):
    """Post a CSV to /api/week/csv and return the response."""
    return client.post(
        "/api/week/csv",
        data={
            "hours_online": str(hours_online),
            "gas_cost": str(gas_cost),
            "other_expenses": str(other_expenses),
        },
        files={"file": ("week.csv", io.BytesIO(csv_bytes), "text/csv")},
    )


# ---------------------------------------------------------------------------
# Core correctness tests
# ---------------------------------------------------------------------------

SAMPLE_ROWS = [
    ("2026-11-10", 18.50, 3.00, 12.4, 22),
    ("2026-11-10", 22.75, 0.00, 15.1, 28),
    ("2026-11-10", 14.00, 2.50,  9.8, 18),
    ("2026-11-11", 27.30, 5.00, 18.6, 35),
    ("2026-11-11", 19.80, 0.00, 13.2, 24),
    ("2026-11-12", 31.50, 4.00, 21.0, 40),
    ("2026-11-12", 16.90, 1.50, 11.3, 20),
    ("2026-11-13", 24.60, 3.50, 16.5, 30),
    ("2026-11-14", 20.10, 0.00, 14.0, 26),
    ("2026-11-14", 33.75, 6.00, 22.8, 42),
]

HOURS_ONLINE = 40.0
GAS_COST = 50.0
OTHER = 20.0


def _expected_sums():
    total_earnings = sum(r[1] for r in SAMPLE_ROWS)
    total_tips     = sum(r[2] for r in SAMPLE_ROWS)
    total_miles    = sum(r[3] for r in SAMPLE_ROWS)
    total_minutes  = sum(r[4] for r in SAMPLE_ROWS)
    return total_earnings, total_tips, total_miles, total_minutes


def test_csv_totals_match_week_endpoint(client):
    """CSV upload result equals /api/week called with the summed values."""
    total_earnings, total_tips, total_miles, total_minutes = _expected_sums()

    csv_bytes = make_csv(*SAMPLE_ROWS)
    csv_resp = csv_upload(client, csv_bytes, hours_online=HOURS_ONLINE,
                          gas_cost=GAS_COST, other_expenses=OTHER)
    assert csv_resp.status_code == 200, csv_resp.text
    csv_result = csv_resp.json()

    week_resp = client.post("/api/week", json={
        "gross_earnings": total_earnings,
        "tips": total_tips,
        "hours_online": HOURS_ONLINE,
        "total_miles": total_miles,
        "passenger_miles": total_miles,
        "passenger_minutes": total_minutes,
        "gas_cost": GAS_COST,
        "other_expenses": OTHER,
    })
    assert week_resp.status_code == 200, week_resp.text
    week_result = week_resp.json()

    for key in ("total_income", "cash_hourly", "true_hourly",
                "mileage_deduction", "se_tax_estimate", "suggested_set_aside"):
        assert csv_result[key] == pytest.approx(week_result[key], abs=0.01), \
            f"{key}: CSV={csv_result[key]} vs direct={week_result[key]}"


def test_tips_not_counted_twice(client):
    """Tips appear in total_income exactly once."""
    total_earnings, total_tips, total_miles, total_minutes = _expected_sums()

    csv_bytes = make_csv(*SAMPLE_ROWS)
    result = csv_upload(client, csv_bytes, hours_online=HOURS_ONLINE).json()

    expected_income = round(total_earnings + total_tips, 2)
    assert result["total_income"] == pytest.approx(expected_income, abs=0.01)


def test_csv_with_bom(client):
    """UTF-8 BOM is stripped transparently."""
    csv_bytes = b"\xef\xbb\xbf" + make_csv(*SAMPLE_ROWS[:3])
    resp = csv_upload(client, csv_bytes, hours_online=10.0)
    assert resp.status_code == 200


# ---------------------------------------------------------------------------
# Validation error tests
# ---------------------------------------------------------------------------

def test_missing_column_returns_422(client):
    bad = make_csv(("2026-11-10", 20.0, 2.0, 10.0),
                   header="date,earnings,tips,miles")  # 'minutes' missing
    resp = csv_upload(client, bad, hours_online=10.0)
    assert resp.status_code == 422
    assert "minutes" in resp.json()["detail"].lower()


def test_empty_csv_returns_422(client):
    resp = csv_upload(client, b"", hours_online=10.0)
    assert resp.status_code == 422


def test_header_only_csv_returns_422(client):
    resp = csv_upload(client, b"date,earnings,tips,miles,minutes\n", hours_online=10.0)
    assert resp.status_code == 422
    assert "no data" in resp.json()["detail"].lower()


def test_invalid_numeric_value_returns_422(client):
    bad = make_csv(("2026-11-10", "abc", 2.0, 10.0, 20))
    resp = csv_upload(client, bad, hours_online=10.0)
    assert resp.status_code == 422
    assert "earnings" in resp.json()["detail"].lower()


def test_negative_value_returns_422(client):
    bad = make_csv(("2026-11-10", -5.0, 2.0, 10.0, 20))
    resp = csv_upload(client, bad, hours_online=10.0)
    assert resp.status_code == 422
    assert "negative" in resp.json()["detail"].lower()


# ---------------------------------------------------------------------------
# Form-field validation regression tests (hours_online / gas_cost / other_expenses)
# ---------------------------------------------------------------------------

def csv_upload_raw(client, csv_bytes, **form_data):
    """Like csv_upload but accepts arbitrary form_data kwargs for testing bad inputs."""
    return client.post(
        "/api/week/csv",
        data=form_data,
        files={"file": ("week.csv", io.BytesIO(csv_bytes), "text/csv")},
    )


GOOD_CSV = make_csv(("2026-11-10", 20.0, 2.0, 10.0, 20))


def test_hours_online_zero_returns_422(client):
    resp = csv_upload_raw(client, GOOD_CSV, hours_online="0", gas_cost="0", other_expenses="0")
    assert resp.status_code == 422
    assert "hours_online" in resp.json()["detail"].lower()


def test_hours_online_negative_returns_422(client):
    resp = csv_upload_raw(client, GOOD_CSV, hours_online="-5", gas_cost="0", other_expenses="0")
    assert resp.status_code == 422
    assert "hours_online" in resp.json()["detail"].lower()


def test_hours_online_nonnumeric_returns_422(client):
    # FastAPI itself rejects a non-float Form field with 422 before our code runs.
    resp = csv_upload_raw(client, GOOD_CSV, hours_online="abc", gas_cost="0", other_expenses="0")
    assert resp.status_code == 422


def test_hours_online_missing_returns_422(client):
    # Omitting a required Form field — FastAPI returns 422.
    resp = client.post(
        "/api/week/csv",
        data={"gas_cost": "0", "other_expenses": "0"},
        files={"file": ("week.csv", io.BytesIO(GOOD_CSV), "text/csv")},
    )
    assert resp.status_code == 422


def test_hours_online_blank_returns_422(client):
    resp = csv_upload_raw(client, GOOD_CSV, hours_online="", gas_cost="0", other_expenses="0")
    assert resp.status_code == 422


def test_gas_cost_negative_returns_422(client):
    resp = csv_upload_raw(client, GOOD_CSV, hours_online="10", gas_cost="-1", other_expenses="0")
    assert resp.status_code == 422
    assert "gas_cost" in resp.json()["detail"].lower()


def test_other_expenses_negative_returns_422(client):
    resp = csv_upload_raw(client, GOOD_CSV, hours_online="10", gas_cost="0", other_expenses="-0.01")
    assert resp.status_code == 422
    assert "other_expenses" in resp.json()["detail"].lower()


def test_gas_cost_nonnumeric_returns_422(client):
    resp = csv_upload_raw(client, GOOD_CSV, hours_online="10", gas_cost="bad", other_expenses="0")
    assert resp.status_code == 422


def test_valid_zero_costs_still_succeeds(client):
    """gas_cost and other_expenses default to zero; explicit zeros are accepted."""
    resp = csv_upload_raw(client, GOOD_CSV, hours_online="10", gas_cost="0", other_expenses="0")
    assert resp.status_code == 200
