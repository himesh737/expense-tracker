"""Building the Gemini prompt and reading its reply."""
from langchain_core.messages import HumanMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from budget import CURRENCY, money, percent_used

MODEL = "gemini-2.5-flash"


def summarize_categories(totals):
    """One line per category, e.g. '- Food: ₹500.00 (29% of spending)'. Expects totals sorted highest first."""
    grand_total = totals.sum()
    return "\n".join(
        f"- {category}: {money(amount)}"
        + (f" ({amount / grand_total:.0%} of spending)" if grand_total > 0 else "")
        for category, amount in totals.items()
    )


def build_prompt(budget, spent, remaining, days_left, totals):
    return f"""You are a practical personal finance advisor. Review this month's spending and give specific, realistic advice.

## Spending data
- Monthly budget: {money(budget)}
- Spent so far: {money(spent)} ({percent_used(spent, budget):.0f}% of budget)
- Remaining: {money(remaining)}
- Days left in the month: {days_left}

Spending by category (highest first):
{summarize_categories(totals)}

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


def response_text(content):
    """Gemini may return a list of content blocks instead of a string; keep only the text."""
    if isinstance(content, str):
        return content
    return "".join(
        block.get("text", "") if isinstance(block, dict) else str(block)
        for block in content
        if not isinstance(block, dict) or block.get("type") == "text"
    )


def generate_report(prompt, api_key):
    """Ask Gemini for the report and return it as markdown text."""
    llm = ChatGoogleGenerativeAI(model=MODEL, api_key=api_key)
    response = llm.invoke([HumanMessage(content=prompt)])
    return response_text(response.content)
