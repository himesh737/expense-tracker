"""BudgetWise: the Streamlit UI. The logic lives in parsing, budget, report and charts."""
import os
from pathlib import Path

import joblib
import pandas as pd
import streamlit as st

from budget import category_totals, days_left_in_month, money, remaining_budget
from categorizer import CATEGORIES, categorize, gemini_classify, normalize
from charts import BAR_COLOR, pie_chart, to_png
from parsing import guess_column, parse_amounts, read_expenses
from report import build_prompt, generate_report

SAMPLE_FILE = Path(__file__).parent / "expenses.csv"
BANK_SAMPLE_FILE = Path(__file__).parent / "data" / "synthetic_transactions.csv"
MODEL_FILE = Path(__file__).parent / "models" / "categorizer.joblib"

st.set_page_config(
    page_title="BudgetWise",
    page_icon="💵",
    layout="wide"
)

if "expenses" not in st.session_state:
    st.session_state.expenses = pd.DataFrame(columns=["Date", "Category", "Amount"])

st.title("💹 BudgetWise")
st.html("<h3>An AI-powered smart budgeting and expense management dashboard</h3>")

st.markdown("""
<style>
/* 1. Base App Background - High-end Deep Slate Gradient */
.stApp {
    background: linear-gradient(135deg, #030712, #0F172A, #1E293B) !important;
}

/* 2. Global Typography Fix - Forces all text to be crisp and readable */
h1, h2, h3, p, span, label, div[data-testid="stWidgetLabel"] p {
    color: #F9FAFB !important;
}

/* 3. Input Boxes & Dropdowns - Sleek dark glassmorphism */
div[data-baseweb="input"], div[data-baseweb="select"], .stSelectbox div {
    background-color: #111827 !important;
    border: 1px solid #374151 !important;
    border-radius: 8px !important;
}

/* Ensure typed text and dropdown selections are bright white */
input, div[data-baseweb="select"] span, div[role="listbox"] {
    color: #FFFFFF !important;
}

/* 4. File Uploader Dropzone - Modernized dashed container */
div[data-testid="stFileUploaderDropzone"] {
    background-color: #111827 !important;
    border: 2px dashed #4B5563 !important;
    border-radius: 12px !important;
}

/* 5. Premium Floating Metric Cards */
[data-testid="stMetric"] {
    background: rgba(31, 41, 55, 0.6) !important;
    backdrop-filter: blur(8px);
    border: 1px solid rgba(255, 255, 255, 0.05) !important;
    padding: 20px;
    border-radius: 14px;
    box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.3);
    transition: transform 0.2s ease, border-color 0.2s ease;
}

[data-testid="stMetric"]:hover {
    transform: translateY(-2px);
    border-color: rgba(255, 255, 255, 0.15) !important;
}

/* Force metric numbers to be bright white */
[data-testid="stMetricValue"] {
    color: #FFFFFF !important;
}

/* 6. Professional Action, Form Submit, & Download Buttons with an Ultra-Premium Glow Effect */
html body div.stApp [data-testid="stFormSubmitButton"] button,
html body div.stApp [data-testid="stButton"] button,
html body div.stApp [data-testid="stDownloadButton"] button,
html body div.stApp button[data-testid^="baseButton-"] {
    /*background: linear-gradient(135deg, #2563EB, #1D4ED8) !important;*/
    color: #FFFFFF !important;
    border: 1px solid rgba(96, 165, 250, 0.5) !important;
    font-weight: 600 !important;
    padding: 0.6rem 1.8rem !important;
    border-radius: 8px !important;
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    
    /* THE GLOW: Persistent neon under-glow */
    box-shadow: 0 0 15px rgba(37, 99, 235, 0.5), 0 4px 6px rgba(0, 0, 0, 0.3) !important;
    transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1) !important;
}

html body div.stApp [data-testid="stFormSubmitButton"] button:hover,
html body div.stApp [data-testid="stButton"] button:hover,
html body div.stApp [data-testid="stDownloadButton"] button:hover,
html body div.stApp button[data-testid^="baseButton-"]:hover {
    transform: translateY(-2px) !important;
    background: linear-gradient(135deg, #3B82F6, #2563EB) !important;
    border-color: #93C5FD !important;
    color: #FFFFFF !important;
    
    /* THE HOVER GLOW: Intensified radiant bloom */
    box-shadow: 0 0 25px rgba(59, 130, 246, 0.85), 0 8px 16px rgba(37, 99, 235, 0.4) !important;
}

html body div.stApp [data-testid="stFormSubmitButton"] button:active,
html body div.stApp [data-testid="stButton"] button:active,
html body div.stApp [data-testid="stDownloadButton"] button:active,
html body div.stApp button[data-testid^="baseButton-"]:active {
    transform: translateY(1px) !important;
    box-shadow: 0 0 10px rgba(37, 99, 235, 0.6) !important;
}
</style>
""", unsafe_allow_html=True)

def reset_results():
    """Forget results and the AI report, e.g. when the data changes."""
    st.session_state.calculated = False  # don't show results from a previous dataset
    st.session_state.report = None


# A button is only True on the rerun right after the click, so remember the
# choice in session_state; otherwise the sample data vanishes on the next click.
def use_sample_data(kind):
    """kind: None (no sample), "expenses" (expenses.csv) or "bank" (sample bank statement)."""
    st.session_state.use_sample = kind
    st.session_state.auto_categorise = kind == "bank"  # the bank sample shows off auto-categorisation
    reset_results()


def load_sample(kind):
    if kind == "bank":
        # Hide the answers: a real statement has no category (or merchant) column
        return read_expenses(BANK_SAMPLE_FILE).drop(columns=["category", "merchant"])
    return read_expenses(SAMPLE_FILE)


MISSING_KEY_HELP = (
    "No `GOOGLE_API_KEY` found. Running locally: add it to `.streamlit/secrets.toml`. "
    "On Streamlit Community Cloud: open the app's **⋮ menu → Settings → Secrets** and add "
    '`GOOGLE_API_KEY = "your_key"`, then save.'
)


def get_api_key():
    """The Gemini key from Streamlit secrets, or from an environment variable."""
    try:
        key = st.secrets.get("GOOGLE_API_KEY")
    except Exception:  # no secrets file at all
        key = None
    return key or os.environ.get("GOOGLE_API_KEY")


@st.cache_resource  # load the model once, not on every rerun
def load_categorizer():
    return joblib.load(MODEL_FILE)


@st.cache_data(show_spinner=False)  # Streamlit reruns on every click; don't re-ask Gemini each time
def ask_gemini_cached(texts, _api_key):
    return gemini_classify(list(texts), _api_key)


def auto_categorize(df, desc_col):
    """Add a 'Category (predicted)' column from the descriptions and return its name.

    Model first; rows it's unsure about (usually unseen merchants) go to Gemini if the
    user opts in, otherwise to the keyword rules. No trained model: keyword rules only.
    """
    texts = df[desc_col].map(normalize)
    model = load_categorizer() if MODEL_FILE.exists() else None
    ask_llm = None

    if model is None:
        st.warning("No trained model found (run `python train_categorizer.py`), so keyword rules are used instead.")
    else:
        api_key = get_api_key()
        use_gemini = st.checkbox(
            "Ask Gemini about transactions the model isn't sure about",
            disabled=not api_key, on_change=reset_results,
            help="Sends those transaction descriptions (with numbers removed) to Google Gemini. "
                 + ("" if api_key else "\n\n" + MISSING_KEY_HELP),
        )
        if use_gemini:
            def ask_llm(batch):
                try:
                    with st.spinner(f"Asking Gemini about {len(batch)} transactions..."):
                        return ask_gemini_cached(tuple(batch), api_key)
                except Exception as e:
                    st.warning(f"Gemini failed ({e}), so keyword rules were used for those transactions.")
                    return None

    result = categorize(texts, model, ask_llm)
    df["Category (predicted)"] = result["category"].values
    df["Confidence"] = result["confidence"].values
    df["Source"] = result["source"].values
    shown = [desc_col, "Category (predicted)", "Source"] + (["Confidence"] if model is not None else [])
    st.dataframe(df[shown], hide_index=True)
    return "Category (predicted)"


def show_results(df, amount_col, category_col, budget):
    """Summary, AI report, charts and export. Used by both upload and manual mode."""
    totals = category_totals(df, category_col, amount_col)
    spent = totals.sum()
    # Recomputed every rerun (not stored) so budget edits show up straight away
    remaining = remaining_budget(budget, spent)
    days_left = days_left_in_month()

    # Expense Summary
    st.subheader("Expense Summary")
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Expenses", money(spent))
    col2.metric("Budget", money(budget))
    if remaining >= 0:
        col3.metric("Remaining Budget", money(remaining))
    else:
        col3.metric("Over Budget", money(-remaining))

    if budget <= 0:
        st.info("Enter your monthly budget at the top to see your remaining and daily budget.")
    elif remaining >= 0:
        st.success(f"You can spend {money(remaining / days_left)} per day for the rest of the month.")
    else:
        st.error(f"You have exceeded your budget by {money(-remaining)}!")

    # AI Report
    st.divider()
    st.subheader("🤖 AI-Generated Expense Report")

    if st.button("Generate Report"):
        api_key = get_api_key()
        if not api_key:
            st.warning(MISSING_KEY_HELP)
        else:
            prompt = build_prompt(budget, spent, remaining, days_left, totals)
            with st.spinner("Gemini is analyzing your spending habits..."):
                try:
                    st.session_state.report = generate_report(prompt, api_key)
                except Exception as e:
                    st.error(f"Failed to generate report. Error: {e}")

    # Shown from session_state so the report survives later reruns
    if st.session_state.get("report"):
        st.markdown(st.session_state.report)

    # Expense Visualization
    st.divider()
    st.subheader("📊 Expense Visualization")
    st.bar_chart(totals, sort=True, horizontal=True, color=BAR_COLOR)

    fig = pie_chart(totals)
    _, chart_col, _ = st.columns([1, 2, 1])
    with chart_col:
        st.pyplot(fig, width="stretch")

    # Export
    st.divider()
    st.subheader("⬇️ Export")
    st.download_button(
        "Download Circular Expense Chart",
        data=to_png(fig),
        file_name="expense_chart.png",
        mime="image/png",
    )


def upload_mode(uploaded_file, budget):
    df = read_expenses(uploaded_file) if uploaded_file is not None else load_sample(st.session_state.use_sample)

    # Pre-select the columns whose names look right (falls back to the first column)
    cols = list(df.columns)
    amount_col = st.selectbox(
        "Please select the column that contains the amount/expenses:",
        cols, index=guess_column(cols, "amount"),
    )
    # Changing either of these changes the categories, so old results are reset
    auto = st.checkbox(
        "My file has no categories: auto-categorise using descriptions",
        key="auto_categorise", on_change=reset_results,
    )
    if auto:
        desc_col = st.selectbox(
            "Column with transaction descriptions:",
            cols, index=guess_column(cols, "desc"), on_change=reset_results,
        )
        category_col = auto_categorize(df, desc_col)
    else:
        category_col = st.selectbox(
            "Please select the column that contains the categories of your expenses:",
            cols, index=guess_column(cols, "categ"),
        )

    if st.button("Calculate Expenses"):
        df[amount_col] = parse_amounts(df[amount_col])
        st.session_state.calculated = True
        st.session_state.report = None
        # Store the inputs; everything derived from them is recomputed in show_results
        st.session_state.df = df
        st.session_state.amount_col = amount_col
        st.session_state.category_col = category_col

    if st.session_state.get("calculated"):
        show_results(
            st.session_state.df,
            st.session_state.amount_col,
            st.session_state.category_col,
            budget,
        )


def manual_mode(budget):
    with st.form("expense_form"):
        expense_date = st.date_input("Date")
        category = st.selectbox("Category", CATEGORIES)
        amount = st.number_input("Amount", min_value=0.0, step=100.0)

        st.caption("Please click 'Add Expense' after entering all details.")
        submitted = st.form_submit_button("Add Expense")

    st.subheader("My Expense Table")
    if submitted:
        new_expense = pd.DataFrame({"Date": [expense_date], "Category": [category], "Amount": [amount]})
        st.session_state.expenses = pd.concat([st.session_state.expenses, new_expense], ignore_index=True)
        st.session_state.report = None
        st.success("Expense added successfully!")

    expenses = st.session_state.expenses
    if expenses.empty:
        st.info("No expenses added yet.")
        return

    display_df = expenses.copy()
    display_df.insert(0, "S.No", range(1, len(display_df) + 1))
    display_df["Delete"] = False

    # Only the Delete column is editable, so the table always matches the totals
    edited_df = st.data_editor(
        display_df,
        hide_index=True,
        width="stretch",
        column_config={
            "S.No": st.column_config.NumberColumn("S.No", disabled=True),
            "Delete": st.column_config.CheckboxColumn("Delete", help="Select expenses to delete"),
        },
        disabled=["S.No", "Date", "Category", "Amount"],
    )

    st.caption("To delete an expense, please select the check-box shown under the 'Delete' section and click 'Delete Selected Expenses'.")
    if st.button("Delete Selected Expenses"):
        remaining_rows = edited_df[~edited_df["Delete"]]
        st.session_state.expenses = remaining_rows[["Date", "Category", "Amount"]].reset_index(drop=True)
        st.session_state.report = None
        st.success("Selected expenses deleted!")
        st.rerun()

    st.download_button(
        "📥 Download Expense Table",
        data=expenses.to_csv(index=False).encode("utf-8"),
        file_name="expense_table.csv",
        mime="text/csv",
    )

    st.divider()
    st.button("Calculate Expenses", on_click=lambda: st.session_state.update(calculated=True))
    if st.session_state.get("calculated"):
        show_results(expenses, "Amount", "Category", budget)


# Input Section
budget = st.number_input("Please enter your budget for the current month", min_value=0.0, step=100.0)

# Any change of file (new upload, replaced or removed) resets the old results
uploaded_file = st.file_uploader(
    "Upload your expenses file",
    type=["csv", "xlsx"],
    on_change=use_sample_data, args=(None,),
)

if uploaded_file is None and st.session_state.get("use_sample") == "bank":
    st.info(
        "Showing a sample bank statement: 800 synthetic transactions with no category column, "
        "auto-categorised from their descriptions. The model was trained on this data, so this "
        "demonstrates the feature rather than its accuracy. Upload your own file to replace it."
    )
    st.button("Clear sample data", on_click=use_sample_data, args=(None,))
elif uploaded_file is None and st.session_state.get("use_sample"):
    st.info("Showing sample data. Upload your own file to replace it.")
    st.button("Clear sample data", on_click=use_sample_data, args=(None,))
elif uploaded_file is None:
    col1, col2 = st.columns(2)
    col1.button("Try sample data", on_click=use_sample_data, args=("expenses",), width="stretch")
    col2.button("Try a sample bank statement", on_click=use_sample_data, args=("bank",), width="stretch")

if uploaded_file is not None or st.session_state.get("use_sample"):
    upload_mode(uploaded_file, budget)
elif st.toggle("Manually input expenses"):
    manual_mode(budget)


# Feedback Section
st.divider()
st.write("How would you rate your experience with us?")


def thank_user():
    st.session_state.submitted = True


st.feedback("stars", key="rating", on_change=thank_user)

if st.session_state.get("submitted"):
    st.success("Thank you for your valuable feedback!")
