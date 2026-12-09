import pandas as pd
import pytest

from parsing import guess_column, parse_amounts


def test_rupee_prefix_with_dot_is_not_a_decimal_point():
    # The old regex deleted every non-digit except "." and "-",
    # so "Rs. 500" became ".500" and was read as 0.5.
    assert parse_amounts(pd.Series(["Rs. 500"])).tolist() == [500.0]


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Rs.500", 500.0),
        ("₹1,234.50", 1234.5),
        ("$579.9", 579.9),
        ("-200", -200.0),
        ("1,00,000", 100000.0),  # Indian digit grouping
        ("abc", 0.0),
        (None, 0.0),
    ],
)
def test_parse_amounts(text, expected):
    assert parse_amounts(pd.Series([text])).tolist() == [expected]


def test_guess_column_handles_non_text_headers():
    # Excel headers can be numbers, dates or empty; .lower() on them used to crash
    columns = [2024, None, "Amount", "Category"]
    assert guess_column(columns, "amount") == 2
    assert guess_column(columns, "categ") == 3
    assert guess_column(columns, "missing") == 0
