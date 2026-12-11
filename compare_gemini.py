"""On merchants the model has never seen, compare:
  keyword rules | model | model + rules when unsure | model + Gemini when unsure | Gemini alone

Run from the repo root:  python compare_gemini.py [n_splits]   (default 3, max 5)
Uses the same unseen-merchant splits as train_categorizer.py (the first n of its 5).
The API key comes from GOOGLE_API_KEY or .streamlit/secrets.toml. Each split makes a
few Gemini requests (100 transactions per request).
"""
import os
import sys
import time
import tomllib
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score
from sklearn.model_selection import GroupShuffleSplit

from categorizer import categorize, gemini_classify, make_model, normalize, rule_predict

DATA_FILE = "data/synthetic_transactions.csv"


def api_key():
    if os.environ.get("GOOGLE_API_KEY"):
        return os.environ["GOOGLE_API_KEY"]
    secrets = Path(".streamlit/secrets.toml")
    if secrets.exists():
        key = tomllib.loads(secrets.read_text()).get("GOOGLE_API_KEY")
        if key:
            return key
    raise SystemExit("Set GOOGLE_API_KEY or add it to .streamlit/secrets.toml")


key = api_key()
n_splits = int(sys.argv[1]) if len(sys.argv) > 1 else 3

df = pd.read_csv(DATA_FILE)
df["text"] = df["description"].map(normalize)
df = df.drop_duplicates(subset=["text", "category"]).reset_index(drop=True)

scores = {name: [] for name in
          ["Keyword rules", "Model", "Model + rules when unsure", "Model + Gemini when unsure", "Gemini alone"]}
sent_to_gemini, gemini_seconds = [], []

splits = GroupShuffleSplit(n_splits=5, test_size=0.25, random_state=0).split(df, groups=df["merchant"])
for n, (train_idx, test_idx) in enumerate(splits, start=1):
    if n > n_splits:
        break
    train, test = df.iloc[train_idx], df.iloc[test_idx]
    texts, truth = list(test.text), list(test.category)
    model = make_model().fit(train.text, train.category)

    asked = []
    def ask_gemini(batch):
        asked.append(len(batch))
        start = time.perf_counter()
        labels = gemini_classify(batch, key)
        gemini_seconds.append(time.perf_counter() - start)
        return labels

    scores["Keyword rules"].append(accuracy_score(truth, [rule_predict(t) for t in texts]))
    scores["Model"].append(accuracy_score(truth, model.predict(texts)))
    scores["Model + rules when unsure"].append(accuracy_score(truth, categorize(texts, model)["category"]))
    scores["Model + Gemini when unsure"].append(accuracy_score(truth, categorize(texts, model, ask_gemini)["category"]))
    scores["Gemini alone"].append(accuracy_score(truth, gemini_classify(texts, key)))
    sent_to_gemini.append(sum(asked) / len(texts))
    print(f"split {n}: {len(texts)} test rows, {sum(asked)} sent to Gemini by the hybrid")

print(f"\nUnseen-merchant accuracy ({n_splits} splits, {DATA_FILE}):")
for name, s in scores.items():
    print(f"  {name:28s} {np.mean(s):.1%} ± {np.std(s):.1%}")
print(f"\nThe hybrid sent {np.mean(sent_to_gemini):.0%} of transactions to Gemini; "
      f"{np.mean(gemini_seconds):.1f} s per Gemini request on average.")
