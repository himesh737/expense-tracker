"""Train the transaction categoriser and report how well it really works.

Run from the repo root:  python train_categorizer.py [path/to/transactions.csv]
Default data: data/synthetic_transactions.csv (SYNTHETIC; see data/generate_transactions.py).

Two evaluations:
1. Random 80/20 split: the usual method. The same merchants appear in train and
   test, so this mostly measures "does it recognise merchants it has seen?"
2. Unseen merchants (only if the CSV has a 'merchant' column): merchants never
   overlap between train and test. This is the honest number for new merchants.
"""
import os
import sys
import time

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import (ConfusionMatrixDisplay, accuracy_score,
                             classification_report, f1_score)
from sklearn.model_selection import GroupShuffleSplit, train_test_split

from categorizer import MIN_CONFIDENCE, categorize, make_model, normalize, rule_predict

DATA_FILE = sys.argv[1] if len(sys.argv) > 1 else "data/synthetic_transactions.csv"
MODEL_FILE = "models/categorizer.joblib"

df = pd.read_csv(DATA_FILE)
df["text"] = df["description"].map(normalize)
df = df.drop_duplicates(subset=["text", "category"]).reset_index(drop=True)
print(f"{DATA_FILE}: {len(df)} unique transactions\n{df.category.value_counts().to_string()}\n")

# ---------------------------------------------------------------------------
# 1. Random split
# ---------------------------------------------------------------------------
X_train, X_test, y_train, y_test = train_test_split(
    df.text, df.category, test_size=0.2, stratify=df.category, random_state=42)

model = make_model().fit(X_train, y_train)

start = time.perf_counter()
pred = model.predict(X_test)
ms_per_txn = (time.perf_counter() - start) / len(X_test) * 1000
rule_pred = [rule_predict(t) for t in X_test]

print("=== Random 80/20 split (merchants overlap between train and test) ===")
print(f"ML model      accuracy {accuracy_score(y_test, pred):.1%}  macro-F1 {f1_score(y_test, pred, average='macro'):.2f}")
print(f"Keyword rules accuracy {accuracy_score(y_test, rule_pred):.1%}  macro-F1 {f1_score(y_test, rule_pred, average='macro'):.2f}")
print(f"Speed: {ms_per_txn:.3f} ms per transaction\n")
print(classification_report(y_test, pred, zero_division=0))

os.makedirs("docs", exist_ok=True)
ConfusionMatrixDisplay.from_predictions(y_test, pred, xticks_rotation=45)
plt.title("Random split (known merchants)")
plt.tight_layout()
plt.savefig("docs/confusion_matrix.png", dpi=150)
plt.close()

# ---------------------------------------------------------------------------
# 2. Unseen merchants
# ---------------------------------------------------------------------------
if "merchant" in df.columns:
    gss = GroupShuffleSplit(n_splits=5, test_size=0.25, random_state=0)
    model_acc, rule_acc, hybrid_acc, misc_acc, confident_share, confident_acc = [], [], [], [], [], []
    for train_idx, test_idx in gss.split(df, groups=df["merchant"]):  # merchants never overlap
        train, test = df.iloc[train_idx], df.iloc[test_idx]
        m = make_model().fit(train.text, train.category)
        proba = m.predict_proba(test.text)
        p = m.classes_[proba.argmax(axis=1)]
        confident = proba.max(axis=1) >= MIN_CONFIDENCE

        model_acc.append(accuracy_score(test.category, p))
        rule_acc.append(accuracy_score(test.category, [rule_predict(t) for t in test.text]))
        hybrid_acc.append(accuracy_score(test.category, categorize(test.text, m)["category"]))  # what the app does
        misc_acc.append(accuracy_score(test.category, np.where(confident, p, "Miscellaneous")))  # the rejected design
        confident_share.append(confident.mean())
        confident_acc.append(accuracy_score(test.category[confident], p[confident]) if confident.any() else np.nan)

    print("=== Unseen merchants (5 group splits, no merchant in both train and test) ===")
    print(f"ML model      accuracy {np.mean(model_acc):.1%} ± {np.std(model_acc):.1%}")
    print(f"Keyword rules accuracy {np.mean(rule_acc):.1%} ± {np.std(rule_acc):.1%}")
    print(f"Model, rules when unsure  {np.mean(hybrid_acc):.1%} ± {np.std(hybrid_acc):.1%}   <- the app without Gemini")
    print(f"Model, Misc when unsure   {np.mean(misc_acc):.1%} ± {np.std(misc_acc):.1%}   (why unsure rows don't go to Miscellaneous)")
    print(f"Model is confident (>= {MIN_CONFIDENCE:.0%}) on {np.mean(confident_share):.0%} of rows, "
          f"and {np.nanmean(confident_acc):.1%} accurate on those.")
    print("The rest are what the app can send to Gemini (python compare_gemini.py measures that).\n")

# ---------------------------------------------------------------------------
# Inspect and save
# ---------------------------------------------------------------------------
vec = model.named_steps["tfidfvectorizer"]
clf = model.named_steps["logisticregression"]
names = vec.get_feature_names_out()
print("Top features per category:")
for i, cat in enumerate(clf.classes_):
    top = clf.coef_[i].argsort()[-6:][::-1]
    print(f"  {cat:15s}", [names[j] for j in top])

model = make_model().fit(df.text, df.category)  # final model uses all the data
os.makedirs("models", exist_ok=True)
joblib.dump(model, MODEL_FILE)
print(f"\nSaved {MODEL_FILE} ({os.path.getsize(MODEL_FILE) / 1024:.0f} KB)")
