"""Decide whether a sentence is an environmental claim.

Trained on sentences labelled by experts (Stammbach et al., 2023). Settings are chosen on the
validation split. The test split is scored once, at the end.
"""
import pickle

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.pipeline import make_pipeline, make_union

from .config import ARTIFACTS, DATA


def build(c):
    features = make_union(TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True),
                          TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=3, sublinear_tf=True))
    return make_pipeline(features, LogisticRegression(alpha=1 / c, class_weight="balanced", max_iter=2000))


def load_split(name):
    table = pd.read_parquet(DATA / "hf" / f"environmental_claims_{name}.parquet")
    return table["text"].tolist(), table["label"].to_numpy()


def train_and_test():
    (x, y), (xv, yv), (xt, yt) = (load_split(s) for s in ("train", "validation", "test"))
    best = (-1,)
    for c in (0.3, 1, 3, 10):
        model = build(c).fit(x, y)
        p = model.predict_proba(xv)[:, 1]
        for cut in np.arange(0.2, 0.81, 0.05):
            score = f1_score(yv, p >= cut)
            if score > best[0]:
                best = (score, c, float(cut), model)
    _, c, cut, model = best
    p = model.predict_proba(xt)[:, 1]
    hit = p >= cut
    rng = np.random.default_rng(0)
    boot = [f1_score(yt[i], hit[i]) for i in (rng.integers(0, len(yt), len(yt)) for _ in range(1000))]
    ARTIFACTS.mkdir(exist_ok=True)
    (ARTIFACTS / "detector.pkl").write_bytes(pickle.dumps((model, cut)))
    return {"train": len(y), "validation": len(yv), "test": len(yt), "claims_in_test": int(yt.sum()),
            "C": c, "cut": round(cut, 2), "f1": round(f1_score(yt, hit), 3),
            "f1_95ci": [round(float(v), 3) for v in np.percentile(boot, (2.5, 97.5))],
            "precision": round(precision_score(yt, hit), 3), "recall": round(recall_score(yt, hit), 3),
            "auroc": round(roc_auc_score(yt, p), 3), "average_precision": round(average_precision_score(yt, p), 3),
            "f1_if_everything_is_a_claim": round(f1_score(yt, np.ones_like(yt)), 3)}


def detect(texts):
    model, cut = pickle.loads((ARTIFACTS / "detector.pkl").read_bytes())  # a file this project wrote itself
    p = model.predict_proba(texts)[:, 1]
    return p >= cut, p
