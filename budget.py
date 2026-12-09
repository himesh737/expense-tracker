"""Budget arithmetic and money formatting. No Streamlit here, so it's easy to test."""
import calendar
from datetime import date

CURRENCY = "₹"


def money(value):
    """Format a number as currency, e.g. 1234.5 -> '₹1,234.50'."""
    return f"{CURRENCY}{value:,.2f}"


def days_left_in_month(today=None):
    """Days left in the month, counting today, so it is always at least 1."""
    today = today or date.today()
    days_in_month = calendar.monthrange(today.year, today.month)[1]
    return days_in_month - today.day + 1


def remaining_budget(budget, spent):
    """Budget minus spending, rounded to paise.

    Rounding stops float error (7679.690000000001 spent) from counting as over
    budget, and '+ 0.0' turns the resulting -0.0 into 0.0 so it never shows as '₹-0.00'.
    """
    return round(budget - spent, 2) + 0.0


def percent_used(spent, budget):
    """Share of the budget already spent, in percent (0 when there is no budget)."""
    return spent / budget * 100 if budget > 0 else 0


def category_totals(df, category_col, amount_col):
    """Total spent per category, highest first. Empty categories count as 'Uncategorized'."""
    categories = df[category_col].fillna("Uncategorized")
    amounts = df[amount_col].astype(float)
    return amounts.groupby(categories).sum().round(2).sort_values(ascending=False)
