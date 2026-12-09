import math
from datetime import date

import pandas as pd
import pytest

from budget import days_left_in_month, money, remaining_budget


@pytest.mark.parametrize(
    "today",
    [date(2026, 12, 31), date(2026, 4, 30), date(2025, 2, 28), date(2024, 2, 29)],
)
def test_last_day_of_month_counts_today(today):
    # Was "days_in_month - day", which gave 0 on the last day (and a divide-by-zero risk)
    assert days_left_in_month(today) == 1


def test_first_day_of_month():
    assert days_left_in_month(date(2026, 12, 1)) == 31


def test_exactly_on_budget_is_not_over_budget():
    # The sample expenses.csv totals 7679.69, but pandas adds it up to 7679.6900000000005
    spent = pd.Series([579.9, 899.79, 1200.0, 2000.0, 500.0, 2500.0]).sum()
    assert 7679.69 - spent < 0  # the float error that made the app say "over budget"

    assert remaining_budget(7679.69, spent) == 0
    assert remaining_budget(7679.69, spent) >= 0  # the app's "not over budget" check


def test_no_negative_zero():
    # round() of a tiny negative gives -0.0, which money() shows as "₹-0.00"
    assert money(round(-0.000001, 2)) == "₹-0.00"

    result = remaining_budget(100.0, 100.000001)
    assert math.copysign(1, result) == 1  # positive zero
    assert money(result) == "₹0.00"


def test_over_and_under_budget():
    assert remaining_budget(1000, 1250.5) == -250.5
    assert remaining_budget(1000, 400.25) == 599.75
