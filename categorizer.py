"""Transaction categorisation: text cleaning, keyword rules, the ML model, and the
hybrid "model first, Gemini when unsure" logic. Shared by the app, the training
script, compare_gemini.py and the tests, so they all behave the same way."""
import json
import re

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

CATEGORIES = ["Food", "Transport", "Entertainment", "Healthcare", "Utilities",
              "Rent", "Shopping", "Transfers", "Miscellaneous"]

def normalize(text):
    """'UPI/DR/4351882/SWIGGY/YESB' -> 'upi dr swiggy yesb'"""
    text = str(text).lower()
    text = re.sub(r"\d+", " ", text)
    text = re.sub(r"[^a-z ]", " ", text)
    return re.sub(r"\s+", " ", text).strip()

KEYWORDS = {
    "Food":          ["swiggy", "zomato", "domino", "mcdonald", "kfc", "cafe", "restaurant", "blinkit", "zepto", "food"],
    "Transport":     ["uber", "ola", "rapido", "irctc", "metro", "petrol", "fuel", "redbus"],
    "Entertainment": ["netflix", "spotify", "bookmyshow", "hotstar", "prime", "disney", "cinema", "movie", "theatre", "steam", "game", "gaming"],
    "Healthcare":    ["pharmacy", "apollo", "medplus", "hospital", "clinic", "pharmeasy"],
    "Utilities":     ["airtel", "jio", "electricity", "recharge", "broadband", "bill"],
    "Rent":          ["rent", "nobroker"],
    "Shopping":      ["amazon", "flipkart", "myntra", "dmart", "ajio", "meesho"],
    "Transfers":     ["person", "p p"],
}

def rule_predict(text):
    for category, words in KEYWORDS.items():
        if any(w in text for w in words):
            return category
    return "Miscellaneous"


# ---------------------------------------------------------------------------
# ML model
# ---------------------------------------------------------------------------
MIN_CONFIDENCE = 0.5  # below this the model is probably looking at a merchant it hasn't seen


def make_model():
    """Character n-grams cope with truncation, typos and odd spacing in bank narrations."""
    return make_pipeline(
        TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), sublinear_tf=True),
        # alpha = 1/C; same as the earlier C=10 (C is deprecated in scikit-learn 1.10)
        LogisticRegression(max_iter=1000, class_weight="balanced", alpha=0.1),
    )


def categorize(texts, model=None, ask_llm=None, min_confidence=MIN_CONFIDENCE):
    """Categorise normalised descriptions.

    - No model: keyword rules.
    - Model: its prediction and confidence. Rows below min_confidence are usually
      merchants it hasn't seen, so they go to ask_llm (e.g. Gemini) if given. With
      no ask_llm, or if it returns None (failed / unavailable), they use the keyword
      rules, which beat labelling them "Miscellaneous" on unseen merchants
      (see train_categorizer.py output).

    Returns a DataFrame with columns category, confidence (None for rules) and source.
    """
    texts = list(texts)
    if model is None:
        return pd.DataFrame({
            "category": [rule_predict(t) for t in texts],
            "confidence": [None] * len(texts),
            "source": ["rules"] * len(texts),
        })

    proba = model.predict_proba(texts)
    confidence = proba.max(axis=1)
    result = pd.DataFrame({
        "category": model.classes_[proba.argmax(axis=1)],
        "confidence": confidence.round(2),  # rounded for display only
        "source": "model",
    })
    # Compare the exact value: rounding first would turn 0.497 into a "confident" 0.50
    unsure = result.index[confidence < min_confidence]
    if len(unsure) == 0:
        return result

    answers = ask_llm([texts[i] for i in unsure]) if ask_llm else None
    if answers is None:
        result.loc[unsure, "category"] = [rule_predict(texts[i]) for i in unsure]
        result.loc[unsure, "source"] = "rules (model unsure)"
    else:
        # Never trust the LLM to stick to our label set
        result.loc[unsure, "category"] = [a if a in CATEGORIES else "Miscellaneous" for a in answers]
        result.loc[unsure, "source"] = "gemini"
    return result


# ---------------------------------------------------------------------------
# Gemini
# ---------------------------------------------------------------------------
GEMINI_BATCH = 100  # transactions per request


def gemini_classify(texts, api_key):
    """Ask Gemini to label each description with one of CATEGORIES (batched).

    Raises ValueError if a reply isn't a JSON list of the right length.
    """
    # Imported here so the rest of this module (and its tests) don't need langchain
    from langchain_google_genai import ChatGoogleGenerativeAI
    from report import MODEL, response_text

    llm = ChatGoogleGenerativeAI(model=MODEL, api_key=api_key)
    labels = []
    for start in range(0, len(texts), GEMINI_BATCH):
        batch = texts[start:start + GEMINI_BATCH]
        numbered = "\n".join(f"{i + 1}. {t}" for i, t in enumerate(batch))
        prompt = (
            "Classify each Indian bank-statement transaction into exactly one of these categories: "
            f"{', '.join(CATEGORIES)}.\n"
            "Person-to-person payments to an individual's name are Transfers.\n"
            "Reply with ONLY a JSON list of category names, in the same order, one per transaction.\n\n"
            f"{numbered}"
        )
        reply = response_text(llm.invoke(prompt).content)
        match = re.search(r"\[.*\]", reply, re.DOTALL)
        if not match:
            raise ValueError(f"Gemini didn't reply with a JSON list: {reply[:200]!r}")
        batch_labels = json.loads(match.group())
        if len(batch_labels) != len(batch):
            raise ValueError(f"Gemini returned {len(batch_labels)} labels for {len(batch)} transactions")
        labels.extend(batch_labels)
    return labels
