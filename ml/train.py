"""Select the binary risk classifier by validation F1, then evaluate on a held-out split."""

import argparse
import csv
import json
from pathlib import Path

import joblib
import sklearn
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.svm import LinearSVC

ROOT = Path(__file__).resolve().parent


def pipeline(model):
    return Pipeline(
        [
            (
                "tfidf",
                FeatureUnion(
                    [
                        (
                            "word",
                            TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True),
                        ),
                        (
                            "char",
                            TfidfVectorizer(
                                analyzer="char", ngram_range=(3, 5), sublinear_tf=True
                            ),
                        ),
                    ]
                ),
            ),
            ("classifier", model),
        ]
    )


def metrics(model, x, y):
    prediction = model.predict(x)
    return {
        "accuracy": accuracy_score(y, prediction),
        "precision": precision_score(y, prediction, zero_division=0),
        "recall": recall_score(y, prediction, zero_division=0),
        "f1": f1_score(y, prediction, zero_division=0),
        "confusion_matrix": confusion_matrix(y, prediction, labels=[0, 1]).tolist(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dataset", type=Path, default=ROOT / "data/indian_messages.tsv"
    )
    args = parser.parse_args()
    with args.dataset.open(encoding="utf8", newline="") as file:
        rows = list(csv.DictReader(file, delimiter="\t"))
    x = [r["text"] for r in rows]
    y = [int(r["label"]) for r in rows]
    x_fit, x_test, y_fit, y_test = train_test_split(
        x, y, test_size=0.2, stratify=y, random_state=42
    )
    x_train, x_val, y_train, y_val = train_test_split(
        x_fit, y_fit, test_size=0.25, stratify=y_fit, random_state=43
    )
    models = {
        "logistic_regression": pipeline(
            LogisticRegression(class_weight="balanced", max_iter=1500)
        ),
        "linear_svm": CalibratedClassifierCV(
            pipeline(LinearSVC(class_weight="balanced", random_state=42)), cv=3
        ),
    }
    validation = {}
    for name, model in models.items():
        model.fit(x_train, y_train)
        validation[name] = metrics(model, x_val, y_val)
    winner = max(
        models, key=lambda name: (validation[name]["f1"], validation[name]["precision"])
    )
    model = models[winner].fit(x_fit, y_fit)
    report = {
        "selected": winner,
        "samples": len(y),
        "test_samples": len(y_test),
        "validation": validation,
        "held_out": metrics(model, x_test, y_test),
        "dataset": args.dataset.name,
        "sklearn": sklearn.__version__,
        "matrix_order": ["safe", "scam"],
        "limitation": "Seed data are synthetic, class-imbalanced and small. Results do not establish field accuracy or calibration.",
    }
    (ROOT / "artifacts").mkdir(exist_ok=True)
    joblib.dump(model, ROOT / "artifacts/model.joblib", compress=3)
    (ROOT / "evaluation.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf8"
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
