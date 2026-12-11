import numpy as np
import pytest

from categorizer import CATEGORIES, KEYWORDS, normalize, rule_predict


def test_normalize_bank_narration():
    assert normalize("UPI/DR/4351882/SWIGGY/YESB") == "upi dr swiggy yesb"


@pytest.mark.parametrize("raw", [None, 12345, "", "   "])
def test_normalize_never_crashes(raw):
    assert isinstance(normalize(raw), str)


@pytest.mark.parametrize(
    "description, expected",
    [
        ("UPI/DR/4351882/SWIGGY/YESB", "Food"),
        ("UBER *TRIP 8812", "Transport"),
        ("NETFLIX.COM 499", "Entertainment"),
        ("Apollo Pharmacy", "Healthcare"),
        ("AIRTEL PREPAID RECHARGE", "Utilities"),
        ("AMAZON PAY INDIA", "Shopping"),
        ("random text xyz", "Miscellaneous"),
    ],
)
def test_rule_predict(description, expected):
    assert rule_predict(normalize(description)) == expected


def test_rules_only_use_known_categories():
    # The model, the rules and the app's manual-entry dropdown share one list
    assert set(KEYWORDS) <= set(CATEGORIES)
    assert "Miscellaneous" in CATEGORIES


# ---------------------------------------------------------------------------
# Hybrid categorize(): model first, then Gemini or keyword rules when unsure
# ---------------------------------------------------------------------------
from categorizer import categorize, make_model  # noqa: E402


@pytest.fixture(scope="module")
def tiny_model():
    texts = ["swiggy order", "zomato food", "kfc meal", "dominos pizza",
             "uber trip", "ola ride", "rapido bike", "irctc ticket"] * 3
    cats = ["Food"] * 4 + ["Transport"] * 4
    return make_model().fit([normalize(t) for t in texts], cats * 3)


KNOWN, UNKNOWN = "swiggy order", "netflix subscription"  # netflix: unseen by tiny_model, but a keyword rule


def test_no_model_uses_rules():
    result = categorize([KNOWN, UNKNOWN])
    assert list(result["category"]) == ["Food", "Entertainment"]
    assert set(result["source"]) == {"rules"}


def test_confident_rows_keep_model_prediction(tiny_model):
    result = categorize([KNOWN], tiny_model, ask_llm=lambda batch: pytest.fail("shouldn't ask"))
    assert result.loc[0, "category"] == "Food" and result.loc[0, "source"] == "model"


def test_unsure_rows_fall_back_to_rules_not_miscellaneous(tiny_model):
    # On unseen merchants this beat labelling them "Miscellaneous" (see train_categorizer.py)
    result = categorize([UNKNOWN], tiny_model, min_confidence=0.99)
    assert result.loc[0, "category"] == "Entertainment"
    assert result.loc[0, "source"] == "rules (model unsure)"


def test_only_unsure_rows_go_to_llm(tiny_model):
    asked = []
    result = categorize([KNOWN, UNKNOWN], tiny_model,
                        ask_llm=lambda batch: asked.extend(batch) or ["Entertainment"] * len(batch),
                        min_confidence=0.85)  # tiny_model: ~0.91 on swiggy, ~0.73 on netflix
    assert UNKNOWN in asked and KNOWN not in asked
    assert result.loc[1, "source"] == "gemini"


def test_llm_labels_outside_category_list_become_miscellaneous(tiny_model):
    result = categorize([UNKNOWN], tiny_model, ask_llm=lambda b: ["Subscriptions"], min_confidence=0.99)
    assert result.loc[0, "category"] == "Miscellaneous"


def test_llm_failure_falls_back_to_rules(tiny_model):
    result = categorize([UNKNOWN], tiny_model, ask_llm=lambda b: None, min_confidence=0.99)
    assert result.loc[0, "category"] == "Entertainment"
    assert result.loc[0, "source"] == "rules (model unsure)"



class FixedConfidenceModel:
    """Stands in for a trained model: always 'Food' with 0.497 confidence."""
    classes_ = np.array(["Food", "Transport"])

    def predict_proba(self, texts):
        return np.array([[0.497, 0.503 - 0.006]] * len(texts))  # max is 0.497


def test_threshold_uses_exact_confidence_not_rounded():
    # 0.497 rounds to 0.50, but it is still below the 0.5 threshold
    result = categorize([UNKNOWN], FixedConfidenceModel())
    assert result.loc[0, "confidence"] == 0.50  # displayed rounded
    assert result.loc[0, "source"] == "rules (model unsure)"
