"""Train and evaluate the versioned customer-review sentiment classifier."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import joblib
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

VERSION = "1.0.0"
LABELS = {"negative": 0, "positive": 1}
DATA_PATH = Path(__file__).parent / "reviews.csv"


def load_reviews(path: Path) -> tuple[list[str], list[int]]:
    frame = pd.read_csv(path).dropna(subset=["review", "sentiment"])
    frame["review"] = frame["review"].astype(str).str.strip()
    frame["sentiment"] = frame["sentiment"].astype(str).str.strip().str.lower()
    frame = frame[frame["sentiment"].isin(LABELS) & frame["review"].ne("")]
    texts = frame["review"].tolist()
    labels = frame["sentiment"].map(LABELS).astype(int).tolist()
    if len(set(labels)) != 2 or not texts:
        raise ValueError(f"Expected non-empty reviews labeled positive or negative in {path}")
    return texts, labels


def make_model() -> Pipeline:
    return Pipeline(
        [
            (
                "tfidf",
                TfidfVectorizer(max_features=10_000, ngram_range=(1, 2), stop_words="english"),
            ),
            ("classifier", LogisticRegression(max_iter=1_000, random_state=42)),
        ]
    )


def evaluate(estimator: Any, x_test: list[str], y_test: list[int]) -> dict[str, float]:
    predicted = estimator.predict(x_test)
    probabilities = estimator.predict_proba(x_test)[:, 1]
    return {
        "accuracy": round(float(accuracy_score(y_test, predicted)), 4),
        "precision_positive": round(float(precision_score(y_test, predicted, zero_division=0)), 4),
        "recall_positive": round(float(recall_score(y_test, predicted, zero_division=0)), 4),
        "f1_positive": round(float(f1_score(y_test, predicted, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, probabilities)), 4),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=DATA_PATH)
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).parent)
    args = parser.parse_args()
    texts, labels = load_reviews(args.data)
    x_train, x_test, y_train, y_test = train_test_split(
        texts, labels, test_size=0.2, random_state=42, stratify=labels
    )

    model = make_model()
    baseline = DummyClassifier(strategy="most_frequent")
    model.fit(x_train, y_train)
    baseline.fit(x_train, y_train)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    model_path = args.output_dir / f"model-{VERSION}.joblib"
    joblib.dump({"model": model, "version": VERSION, "labels": ["Negative", "Positive"]}, model_path)
    result = {
        "model_version": VERSION,
        "dataset": "UCI Sentiment Labelled Sentences (3,000 rows; Amazon, IMDb, Yelp)",
        "task": "positive versus negative customer-review sentiment",
        "training_rows": len(x_train),
        "test_rows": len(x_test),
        "seed": 42,
        "test_size": 0.2,
        "model": "TF-IDF (unigrams and bigrams) + LogisticRegression",
        "metrics": {
            "logistic_regression": evaluate(model, x_test, y_test),
            "majority_baseline": evaluate(baseline, x_test, y_test),
        },
        "vocabulary_size": len(model.named_steps["tfidf"].vocabulary_),
        "artifact_bytes": model_path.stat().st_size,
    }
    (args.output_dir / "metrics.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
