import streamlit as st
import pandas as pd
from io import BytesIO
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage
import matplotlib.pyplot as plt
import calendar
from datetime import date
from pathlib import Path

SAMPLE_FILE = Path(__file__).parent / "expenses.csv"

today = date.today()
days_in_month = calendar.monthrange(today.year, today.month)[1]
days_left = days_in_month - today.day + 1  # includes today, so always >= 1

CURRENCY = "₹"

def money(value):
    """Format a number as currency, e.g. 1234.5 -> '₹1,234.50'."""
    return f"{CURRENCY}{value:,.2f}"

def parse_amounts(series):
    """Turn text like '₹1,234.50', '$579.9' or 'Rs. 500' into numbers.

    Pulls out the first number instead of deleting every non-digit, so the
    dot in 'Rs.' is not mistaken for a decimal point ('Rs. 500' -> 500, not 0.5).
    """
    numbers = (
        series.astype(str)
        .str.replace(",", "", regex=False)
        .str.extract(r"(-?\d+(?:\.\d+)?)", expand=False)
    )
    return pd.to_numeric(numbers, errors="coerce").fillna(0)

def summarize_categories(data, category_col, amount_col):
    """One line per category, highest spending first, e.g. '- Food: ₹500.00 (29% of spending)'."""
    totals = (
        data[category_col].fillna("Uncategorized")
        .pipe(lambda cats: data[amount_col].groupby(cats).sum())
        .sort_values(ascending=False)
    )
    grand_total = totals.sum()
    return "\n".join(
        f"- {category}: {money(amount)}"
        + (f" ({amount / grand_total:.0%} of spending)" if grand_total > 0 else "")
        for category, amount in totals.items()
    )

def response_text(content):
    """Gemini may return a list of content blocks instead of a string; keep only the text."""
    if isinstance(content, str):
        return content
    return "".join(
        block.get("text", "") if isinstance(block, dict) else str(block)
        for block in content
        if not isinstance(block, dict) or block.get("type") == "text"
    )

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

# Input Section
budget = st.number_input("Please enter your budget for the current month", min_value=0.0, step=100.0)

# A button is only True on the rerun right after the click, so remember the
# choice in session_state; otherwise the sample data vanishes on the next click.
def use_sample_data(on):
    st.session_state.use_sample = on
    st.session_state.calculated = False  # don't show results from a previous dataset
    st.session_state.report = None

# Any change of file (new upload, replaced or removed) resets the old results
uploaded_file = st.file_uploader(
    "Upload your expenses file",
    type=["csv", "xlsx"],
    on_change=use_sample_data, args=(False,),
)

if uploaded_file is None and st.session_state.get("use_sample"):
    st.info("Showing sample data. Upload your own file to replace it.")
    st.button("Clear sample data", on_click=use_sample_data, args=(False,))
elif uploaded_file is None:
    st.button("Try sample data", on_click=use_sample_data, args=(True,))

if uploaded_file is not None or st.session_state.get("use_sample"):
    if uploaded_file is None:
        df = pd.read_csv(SAMPLE_FILE, skipinitialspace=True)
        df.columns = df.columns.str.strip()
    elif uploaded_file.name.endswith(".csv"):
        df = pd.read_csv(uploaded_file, skipinitialspace=True)
        df.columns = df.columns.str.strip()
    else:
        df = pd.read_excel(uploaded_file)

    # Pre-select the columns whose names look right (falls back to the first column)
    cols = list(df.columns)
    amount_idx   = next((i for i, c in enumerate(cols) if "amount" in str(c).lower()), 0)
    category_idx = next((i for i, c in enumerate(cols) if "categ" in str(c).lower()), 0)

    amount_col   = st.selectbox("Please select the column that contains the amount/expenses:", cols, index=amount_idx)
    category_col = st.selectbox("Please select the column that contains the categories of your expenses:", cols, index=category_idx)

    if st.button("Calculate Expenses"):
        df[amount_col] = parse_amounts(df[amount_col])

        st.session_state.calculated       = True
        st.session_state.report           = None
        st.session_state.df               = df
        st.session_state.total_expenses   = df[amount_col].sum()
        st.session_state.amount_col       = amount_col
        st.session_state.category_col     = category_col

    if st.session_state.get("calculated"):
        total_expenses   = st.session_state.total_expenses
        # Recomputed so budget edits show up; rounded so float error (e.g. -0.000001) isn't "over budget"
        remaining_budget = round(budget - total_expenses, 2) + 0.0  # "+ 0.0" turns -0.0 into 0.0
        df               = st.session_state.df
        amount_col       = st.session_state.amount_col
        category_col     = st.session_state.category_col

        # Expense Summary
        st.subheader("Expense Summary")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Expenses", money(total_expenses))
        with col2:
            st.metric("Budget", money(budget))
        with col3:
            if remaining_budget >= 0:
                st.metric("Remaining Budget", money(remaining_budget))
            else:
                st.metric("Over Budget", money(-remaining_budget))

        if budget <= 0:
            st.info("Enter your monthly budget at the top to see your remaining and daily budget.")
        elif remaining_budget >= 0:
            daily_budget = remaining_budget / days_left
            st.success(f"You can spend {money(daily_budget)} per day for the rest of the month.")
        else:
            st.error(f"You have exceeded your budget by {money(-remaining_budget)}!")

        # AI Report
        st.divider()
        st.subheader("🤖 AI-Generated Expense Report")

        if st.button("Generate Report"):
            api_key = st.secrets.get("GOOGLE_API_KEY")

            if not api_key:
                st.warning("`GOOGLE_API_KEY` not added to `.streamlit/secrets.toml`.")
            else:
                df[category_col] = df[category_col].fillna("Uncategorized")
                category_summary = summarize_categories(df, category_col, amount_col)

                percent_used = (total_expenses / budget * 100) if budget > 0 else 0
                prompt = f"""You are a practical personal finance advisor. Review this month's spending and give specific, realistic advice.

## Spending data
- Monthly budget: {money(budget)}
- Spent so far: {money(total_expenses)} ({percent_used:.0f}% of budget)
- Remaining: {money(remaining_budget)}
- Days left in the month: {days_left}

Spending by category (highest first):
{category_summary}

## Your report
Write the report in markdown with exactly these three sections:

### Where your money is going
2–3 bullets on the biggest categories. Quote the actual amounts and their share of total spending.

### Where to cut back
2–3 bullets, each naming a specific category and a realistic amount to save per month.

### Plan for the rest of the month
2–3 bullets on how to finish the month within budget, using the remaining amount and days left.
If the user is already over budget, say so clearly but kindly, and focus on limiting further damage.

## Rules
- Base every point on the numbers above. Do not give generic advice like "make a budget" or "track your expenses".
- Use {CURRENCY} for all amounts.
- Keep the whole report under 200 words. Keep the tone encouraging, not preachy.
- Do not add an introduction, conclusion, or disclaimers.
"""
                with st.spinner("Gemini is analyzing your spending habits..."):
                    try:
                        llm = ChatGoogleGenerativeAI(
                            model="gemini-2.5-flash",
                            api_key=api_key
                        )
                        response = llm.invoke([HumanMessage(content=prompt)])
                        st.session_state.report = response_text(response.content)
                    except Exception as e:
                        st.error(f"Failed to generate report. Error: {e}")

        # Shown from session_state so the report survives later reruns
        if st.session_state.get("report"):
            st.markdown(st.session_state.report)

        # Expense Visualization Section
        st.divider()
        st.subheader("📊 Expense Visualization")

        df[category_col] = df[category_col].fillna("Uncategorized")
        category_data = df.groupby(category_col)[amount_col].sum().round(2)

        st.bar_chart(category_data, sort=True, horizontal=True, color="#019FE8")

        fig, ax = plt.subplots(figsize=(4, 4), facecolor="#1E293B")
        ax.set_facecolor("#1E293B")
        
        wedges, texts, autotexts = ax.pie(
            category_data.values,
            labels=category_data.index,
            autopct="%1.1f%%",
            startangle=140,
            textprops={"color": "white", "fontsize": 10}
        )
        
        for autotext in autotexts:
            autotext.set_color("white")
        for text in texts:
            text.set_color("white")
            
        ax.set_title("Expenses by Category", color="white", fontsize=12, pad=10)

        left_space, chart_col, right_space = st.columns([1, 2, 1]) 
        with chart_col:
            st.pyplot(fig, width="stretch")

        # Export Section
        st.divider()
        st.subheader("⬇️ Export")

        buf_chart = BytesIO()
        fig.savefig(buf_chart, format="png", bbox_inches="tight", facecolor="#1E293B")
        plt.close(fig) 

        st.download_button(
            "Download Circular Expense Chart",
            data=buf_chart.getvalue(),
            file_name="expense_chart.png",
            mime="image/png"
        )

# Manual Input Section
else:
    manual_mode = st.toggle("Manually input expenses")

    if manual_mode:

        categories = ["Food","Transport","Entertainment","Healthcare","Utilities","Rent","Shopping","Miscellaneous"]

        with st.form("expense_form"):
            expense_date = st.date_input("Date")
            category = st.selectbox("Category", categories)
            amount = st.number_input("Amount", min_value=0.0, step=100.0)

            st.caption("Please click 'Add Expense' after entering all details.")
            submitted = st.form_submit_button("Add Expense")

        st.subheader("My Expense Table")
        if submitted:
            new_expense = pd.DataFrame({
                "Date": [expense_date],
                "Category": [category],
                "Amount": [amount]
            })

            st.session_state.report = None
            st.session_state.expenses = pd.concat([st.session_state.expenses, new_expense],ignore_index=True)
            st.success("Expense added successfully!")

        if not st.session_state.expenses.empty:

            display_df = st.session_state.expenses.copy()

            display_df.insert(
                0,
                "S.No",
                range(1, len(display_df) + 1)
            )

            display_df["Delete"] = False

            edited_df = st.data_editor(
                display_df,
                hide_index=True,
                width="stretch",
                column_config={
                    "S.No": st.column_config.NumberColumn(
                        "S.No",
                        disabled=True
                    ),
                    "Delete": st.column_config.CheckboxColumn(
                        "Delete",
                        help="Select expenses to delete"
                    )
                },
                disabled=["S.No", "Date", "Category", "Amount"]
            )
            
            st.caption("To delete an expense, please select the check-box shown under the 'Delete' section and click 'Delete Selected Expenses'.")
            if st.button("Delete Selected Expenses"):

                remaining_rows = edited_df[~edited_df["Delete"]]

                st.session_state.expenses = (remaining_rows[["Date", "Category", "Amount"]].reset_index(drop=True))

                st.session_state.report = None
                st.success("Selected expenses deleted!")
                st.rerun()

        else:
            st.info("No expenses added yet.")
        
        st.divider()
        st.button("Calculate Expenses", on_click=lambda: st.session_state.update(calculated=True))
        # Computed on every rerun so "Generate Report" works even before "Calculate Expenses"
        total_expenses = st.session_state.expenses["Amount"].sum()
        remaining_budget = round(budget - total_expenses, 2) + 0.0  # "+ 0.0" turns -0.0 into 0.0
        if st.session_state.get("calculated"):
            st.subheader("Expense Summary")
            cols = st.columns(3)
            with cols[0]:
                st.metric("Total Expenses", money(total_expenses))
            with cols[1]:
                st.metric("Budget", money(budget))
            with cols[2]:
                if remaining_budget >= 0:
                    st.metric("Remaining Budget", money(remaining_budget))
                else:
                    st.metric("Over Budget", money(-remaining_budget))
            if budget <= 0:
                st.info("Enter your monthly budget at the top to see your remaining and daily budget.")
            elif remaining_budget >= 0:
                daily_budget = remaining_budget / days_left
                st.success(f"You can spend {money(daily_budget)} per day for the rest of the month.")
            else:
                st.error(f"You have exceeded your budget by {money(-remaining_budget)}!")
        if not st.session_state.expenses.empty:
            csv = (
                st.session_state.expenses
                .to_csv(index=False)
                .encode("utf-8")
            )
            st.download_button(
                "📥 Download Expense Table",
                data=csv,
                file_name="expense_table.csv",
                mime="text/csv"
            )

            # AI Report
            st.divider()
            st.subheader("AI-Generated Expense Report")

            if st.button("Generate Report"):
                api_key = st.secrets.get("GOOGLE_API_KEY")

                if not api_key:
                    st.warning("`GOOGLE_API_KEY` not added to `.streamlit/secrets.toml`.")
                else:
                    edited_df["Category"] = edited_df["Category"].fillna("Uncategorized")
                    category_summary = summarize_categories(edited_df, "Category", "Amount")
                    
                    percent_used = (total_expenses / budget * 100) if budget > 0 else 0
                    prompt = f"""You are a practical personal finance advisor. Review this month's spending and give specific, realistic advice.

## Spending data
- Monthly budget: {money(budget)}
- Spent so far: {money(total_expenses)} ({percent_used:.0f}% of budget)
- Remaining: {money(remaining_budget)}
- Days left in the month: {days_left}

Spending by category (highest first):
{category_summary}

## Your report
Write the report in markdown with exactly these three sections:

### Where your money is going
2–3 bullets on the biggest categories. Quote the actual amounts and their share of total spending.

### Where to cut back
2–3 bullets, each naming a specific category and a realistic amount to save per month.

### Plan for the rest of the month
2–3 bullets on how to finish the month within budget, using the remaining amount and days left.
If the user is already over budget, say so clearly but kindly, and focus on limiting further damage.

## Rules
- Base every point on the numbers above. Do not give generic advice like "make a budget" or "track your expenses".
- Use {CURRENCY} for all amounts.
- Keep the whole report under 200 words. Keep the tone encouraging, not preachy.
- Do not add an introduction, conclusion, or disclaimers.
"""
                    with st.spinner("Gemini is analyzing your spending habits..."):
                        try:
                            llm = ChatGoogleGenerativeAI(
                                model="gemini-2.5-flash",
                                api_key=api_key
                            )
                            response = llm.invoke([HumanMessage(content=prompt)])
                            st.session_state.report = response_text(response.content)
                        except Exception as e:
                            st.error(f"Failed to generate report. Error: {e}")

            # Shown from session_state so the report survives later reruns
            if st.session_state.get("report"):
                st.markdown(st.session_state.report)
            

            # Expense Visualization Section
            st.divider()
            st.subheader("📊 Expense Visualization")

            edited_df["Category"] = edited_df["Category"].fillna("Uncategorized")
            category_data = edited_df.groupby("Category")["Amount"].sum().round(2)

            st.bar_chart(category_data, sort=True, horizontal=True, color="#019FE8")

            fig, ax = plt.subplots(figsize=(4, 4), facecolor="#1E293B")
            ax.set_facecolor("#1E293B")
            
            wedges, texts, autotexts = ax.pie(
                category_data.values,
                labels=category_data.index,
                autopct="%1.1f%%",
                startangle=140,
                textprops={"color": "white", "fontsize": 10}
            )
            
            for autotext in autotexts:
                autotext.set_color("white")
            for text in texts:
                text.set_color("white")
                
            ax.set_title("Expenses by Category", color="white", fontsize=12, pad=10)

            left_space, chart_col, right_space = st.columns([1, 2, 1]) 
            with chart_col:
                st.pyplot(fig, width="stretch")


            # Export Section
            st.divider()
            st.subheader("Export")

            buf_chart = BytesIO()
            fig.savefig(buf_chart, format="png", bbox_inches="tight", facecolor="#1E293B")
            plt.close(fig) 

            st.download_button(
                "Download Circular Expense Chart",
                data=buf_chart.getvalue(),
                file_name="expense_chart.png",
                mime="image/png"
            )


# Feedback Section
st.divider()
st.write("How would you rate your experience with us?")

def thank_user():
    st.session_state.submitted = True

st.feedback("stars", key="rating", on_change=thank_user)

if st.session_state.get("submitted"):
    st.success("Thank you for your valuable feedback!")