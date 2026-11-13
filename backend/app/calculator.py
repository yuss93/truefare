"""Deterministic pay math. The LLM explains these numbers; it never computes them."""
from datetime import date
from typing import Optional

from pydantic import BaseModel, Field

from . import config


class WeekInput(BaseModel):
    gross_earnings: float = Field(ge=0, description="Driver pay from the app, before tips")
    tips: float = Field(default=0, ge=0)
    hours_online: float = Field(gt=0)
    total_miles: float = Field(ge=0, description="All miles driven while working")
    gas_cost: float = Field(default=0, ge=0)
    other_expenses: float = Field(default=0, ge=0, description="Tolls, car wash, phone, etc.")
    passenger_miles: Optional[float] = Field(default=None, ge=0)
    passenger_minutes: Optional[float] = Field(default=None, ge=0)
    week_of: date = Field(default_factory=date.today)


class Source(BaseModel):
    label: str
    url: str


class WeekResult(BaseModel):
    total_income: float
    cash_hourly: float  # income minus gas & other, per hour
    true_hourly: float  # income minus full vehicle cost (IRS rate) & other, per hour
    mileage_rate: float
    mileage_deduction: float
    net_se_earnings: float
    se_tax_estimate: float
    suggested_set_aside: float
    tlc_minimum: Optional[float] = None
    tlc_shortfall: Optional[float] = None
    sources: list[Source]


def r2(x: float) -> float:
    return round(x + 0.0, 2)


def compute_week(w: WeekInput) -> WeekResult:
    income = w.gross_earnings + w.tips
    rate = config.mileage_rate_for(w.week_of)
    mileage_deduction = w.total_miles * rate

    cash_net = income - w.gas_cost - w.other_expenses
    # IRS rate already covers gas, maintenance, depreciation and insurance, so gas is not subtracted again.
    true_net = income - mileage_deduction - w.other_expenses

    net_se = max(0.0, true_net)
    se_tax = net_se * config.SE_TAXABLE_PORTION * config.SE_TAX_RATE

    sources = [
        Source(label="IRS standard mileage rates", url=config.IRS_MILEAGE_SOURCE),
        Source(label="IRS self-employment tax", url=config.SE_TAX_SOURCE),
    ]

    tlc_min = shortfall = None
    if w.passenger_miles is not None and w.passenger_minutes is not None:
        tlc_min = w.passenger_miles * config.TLC_RATE_PER_MILE + w.passenger_minutes * config.TLC_RATE_PER_MINUTE
        shortfall = max(0.0, tlc_min - w.gross_earnings)  # tips don't count toward the minimum
        sources.append(Source(label="NYC TLC driver pay rates", url=config.TLC_SOURCE))

    return WeekResult(
        total_income=r2(income),
        cash_hourly=r2(cash_net / w.hours_online),
        true_hourly=r2(true_net / w.hours_online),
        mileage_rate=rate,
        mileage_deduction=r2(mileage_deduction),
        net_se_earnings=r2(net_se),
        se_tax_estimate=r2(se_tax),
        # SE tax only; income tax depends on the whole year, so we only flag it.
        suggested_set_aside=r2(se_tax),
        tlc_minimum=None if tlc_min is None else r2(tlc_min),
        tlc_shortfall=None if shortfall is None else r2(shortfall),
        sources=sources,
    )
