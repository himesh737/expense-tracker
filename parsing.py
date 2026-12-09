"""Reading expense files and turning messy amount text into numbers."""
import pandas as pd


def read_expenses(file):
    """Read an uploaded file (or a path) as a DataFrame. CSV and .xlsx are supported."""
    name = str(getattr(file, "name", file)).lower()
    if name.endswith(".csv"):
        df = pd.read_csv(file, skipinitialspace=True)
        df.columns = df.columns.str.strip()
    else:
        df = pd.read_excel(file)
    return df


def parse_amounts(series):
    """Turn text like '₹1,234.50', '$579.9' or 'Rs. 500' into numbers.

    Pulls out the first number instead of deleting every non-digit, so the
    dot in 'Rs.' is not mistaken for a decimal point ('Rs. 500' -> 500, not 0.5).
    Anything without a number becomes 0.
    """
    numbers = (
        series.astype(str)
        .str.replace(",", "", regex=False)
        .str.extract(r"(-?\d+(?:\.\d+)?)", expand=False)
    )
    return pd.to_numeric(numbers, errors="coerce").fillna(0)


def guess_column(columns, keyword):
    """Index of the first column whose name contains keyword (any case), or 0.

    Column names from Excel can be numbers or dates, hence str(c).
    """
    return next((i for i, c in enumerate(columns) if keyword in str(c).lower()), 0)
