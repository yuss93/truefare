from datetime import date

import pytest

from app.calculator import WeekInput, compute_week


def week(**kw):
    base = dict(gross_earnings=1000, tips=100, hours_online=40, total_miles=600,
                gas_cost=120, other_expenses=30, week_of=date(2026, 11, 9))
    base.update(kw)
    return compute_week(WeekInput(**base))


def test_hourly_numbers():
    r = week()
    assert r.total_income == 1100
    assert r.cash_hourly == pytest.approx((1100 - 120 - 30) / 40, abs=0.01)
    assert r.mileage_rate == 0.76  # after the July 2026 revision
    assert r.mileage_deduction == 456.0
    assert r.true_hourly == pytest.approx((1100 - 456 - 30) / 40, abs=0.01)


def test_mileage_rate_first_half_of_2026():
    assert week(week_of=date(2026, 3, 2)).mileage_rate == 0.725


def test_se_tax():
    r = week()
    assert r.se_tax_estimate == pytest.approx(614 * 0.9235 * 0.153, abs=0.01)


def test_no_negative_se_tax_on_loss():
    r = week(gross_earnings=100, tips=0)
    assert r.net_se_earnings == 0 and r.se_tax_estimate == 0


def test_tlc_shortfall():
    # 300 passenger miles, 900 passenger minutes -> 384.90 + 612.90 = 997.80
    r = week(gross_earnings=950, passenger_miles=300, passenger_minutes=900)
    assert r.tlc_minimum == 997.8
    assert r.tlc_shortfall == 47.8


def test_tlc_skipped_without_trip_data():
    assert week().tlc_minimum is None
