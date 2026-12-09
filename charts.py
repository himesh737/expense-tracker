"""Matplotlib charts in the app's dark theme."""
from io import BytesIO

import matplotlib.pyplot as plt

BACKGROUND = "#1E293B"
BAR_COLOR = "#019FE8"


def pie_chart(totals):
    """Pie chart of spending per category, from category_totals()."""
    fig, ax = plt.subplots(figsize=(4, 4), facecolor=BACKGROUND)
    ax.set_facecolor(BACKGROUND)
    ax.pie(
        totals.values,
        labels=totals.index,
        autopct="%1.1f%%",
        startangle=140,
        textprops={"color": "white", "fontsize": 10},
    )
    ax.set_title("Expenses by Category", color="white", fontsize=12, pad=10)
    return fig


def to_png(fig):
    """PNG bytes of the figure, for the download button. Closes the figure."""
    buf = BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", facecolor=BACKGROUND)
    plt.close(fig)
    return buf.getvalue()
